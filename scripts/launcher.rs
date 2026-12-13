//! Pass the original arguments directly to a Windows executable, without a shell.
use std::{env, ffi::OsString, io, process::Command};

fn run() -> io::Result<i32> {
    let exe = env::current_exe()?;
    let base = exe.parent().and_then(|p| p.parent())
        .ok_or_else(|| io::Error::other("Missing CodexAmber installation"))?;
    let args: Vec<OsString> = env::args_os().skip(1).collect();
    let status = if args.len() == 1 && args[0] == "settings" {
        Command::new(base.join("build/tools/Scripts/python.exe"))
            .arg("-I").arg(base.join("settings/settings.py")).status()?
    } else {
        Command::new(base.join("bin/codex.exe")).args(args).status()?
    };
    Ok(status.code().unwrap_or(1))
}

fn main() {
    std::process::exit(run().unwrap_or_else(|err| {
        eprintln!("Cannot start CodexAmber ({err}). Run scripts/install.ps1 again.");
        1
    }));
}
