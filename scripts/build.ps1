param([switch]$CheckOnly, [string]$LauncherOutput)
$ErrorActionPreference = 'Stop'
if ($LauncherOutput) {
    $tools = "$env:LOCALAPPDATA\CodexAmber\build\rustup\toolchains"
    $rust = Get-ChildItem "$tools\*-x86_64-pc-windows-msvc\bin\rustc.exe" -File |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (!$rust) { throw 'Missing private Rust toolchain.' }
}
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (!$vs) { throw 'Visual Studio with the C++ desktop workload is required' }
& "$vs\Common7\Tools\Launch-VsDevShell.ps1" -Arch amd64 -HostArch amd64 -SkipAutomaticLocation
if ($LauncherOutput) {
    & $rust.FullName --edition=2021 -C opt-level=s -C strip=symbols -C target-feature=+crt-static "$PSScriptRoot\launcher.rs" -o $LauncherOutput
    exit $LASTEXITCODE
}
$env:Path = "$env:AMBER_RUST_BIN;$env:AMBER_TOOLS;$env:Path;$env:ProgramFiles\Git\usr\bin"
$env:LIBSQLITE3_FLAGS = 'SQLITE_DISABLE_INTRINSIC'
$env:CARGO_NET_GIT_FETCH_WITH_CLI = 'true'
$env:CARGO_NET_RETRY = '4'
$env:CARGO_HTTP_TIMEOUT = '180'
$env:GIT_CONFIG_COUNT = '1'
$env:GIT_CONFIG_KEY_0 = 'core.longpaths'
$env:GIT_CONFIG_VALUE_0 = 'true'
$env:GIT_TERMINAL_PROMPT = '0'
$env:CARGO_PROFILE_RELEASE_LTO = 'off'
$env:CARGO_PROFILE_RELEASE_DEBUG = '0'
$env:CARGO_PROFILE_RELEASE_OPT_LEVEL = '0'
$env:CARGO_PROFILE_RELEASE_CODEGEN_UNITS = '64'
$env:CARGO_PROFILE_RELEASE_STRIP = 'symbols'
$env:CARGO_BUILD_JOBS = '6'
foreach ($tool in 'cl','git','cmake','protoc','ninja') {
    Get-Command "$tool.exe" -ErrorAction Stop | Select-Object -ExpandProperty Source
}
$rustup = Join-Path $env:AMBER_RUST_BIN 'rustup.exe'
& $rustup toolchain install $env:RUSTUP_TOOLCHAIN --profile minimal --no-self-update
if ($LASTEXITCODE) { throw 'Cannot install pinned Rust toolchain' }
$cargo = Join-Path $env:AMBER_RUST_BIN 'cargo.exe'
if ($CheckOnly) {
    & $cargo metadata --locked --no-deps --format-version 1 | Out-Null
} else {
    & $cargo build --release --locked -p codex-cli --bin codex
}
exit $LASTEXITCODE
