param([switch]$IncludeHil, [string]$Build = "$env:TEMP/module16-build")
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force $Build | Out-Null
foreach ($line in Get-Content headers.sha256) {
    $hash, $name = $line.Split(" ")
    $url = switch ($name) {
        "st.h" {"https://raw.githubusercontent.com/STMicroelectronics/cmsis-device-g4/master/Include/stm32g474xx.h"}
        "system_stm32g4xx.h" {"https://raw.githubusercontent.com/STMicroelectronics/cmsis-device-g4/master/Include/system_stm32g4xx.h"}
        default {"https://raw.githubusercontent.com/ARM-software/CMSIS_5/5.9.0/CMSIS/Core/Include/$name"}
    }
    if (!(Test-Path "$Build/$name")) {
        Invoke-WebRequest $url -OutFile "$Build/$name"
    }
    if ((Get-FileHash "$Build/$name").Hash -ne $hash) {throw "Changed header $name"}
}
if (!(Test-Path "$Build/packages/ziglang/zig.exe")) {
    py -3.12 -m pip install --target "$Build/packages" ziglang==0.13.0
    if ($LASTEXITCODE) {throw "zig install failed"}
}
gcc -std=c11 -Wall -Wextra -Werror test.c -o "$Build/test.exe"
if ($LASTEXITCODE) {throw "host compile failed"}
& "$Build/test.exe"
if ($LASTEXITCODE) {throw "host tests failed"}
& "$Build/packages/ziglang/zig.exe" cc -target thumb-freestanding-eabi -mcpu=cortex_m4 -Os -Wall -Wextra -Werror -I $Build -nostdlib -ffreestanding -T flash.ld target.c -o "$Build/target.elf"
if ($LASTEXITCODE) {throw "cross compile failed"}
py -3.12 inspect_image.py "$Build/target.elf"
if ($LASTEXITCODE) {throw "elf check failed"}
gcc -std=c11 -Wall -Wextra -Werror mock.c -o "$Build/mock.exe"
if ($LASTEXITCODE) {throw "mock compile failed"}
& "$Build/mock.exe"
if ($LASTEXITCODE) {throw "mock tests failed"}
& "$Build/packages/ziglang/zig.exe" cc -target thumb-freestanding-eabi -mcpu=cortex_m4 -Os -Wall -Wextra -Werror -I $Build -nostdlib -ffreestanding -DRANGE_TEST -T flash.ld target.c -o "$Build/range.elf"
if ($LASTEXITCODE) {throw "cross compile failed"}
py -3.12 inspect_image.py "$Build/range.elf"
if ($LASTEXITCODE) {throw "elf check failed"}
if (!$IncludeHil) {return}
& "$Build/packages/ziglang/zig.exe" cc -target thumb-freestanding-eabi -mcpu=cortex_m4 -Os -Wall -Wextra -Werror -I $Build -nostdlib -ffreestanding -DISOLATED_HIL -T flash.ld target.c -o "$Build/hil.elf"
if ($LASTEXITCODE) {throw "hil compile failed"}
py -3.12 inspect_image.py "$Build/hil.elf"
if ($LASTEXITCODE) {throw "hil elf check failed"}
