# ReGearArm · Linux toolchain check

The original Ubuntu 22.04 KiCad 6 installation is unchanged. KiCad 9.0.9 is installed for this user under `~/.local/opt/regear-kicad9`. Separate library and settings paths prevent loading KiCad 6 libraries or the older pcbnew bindings.

| Check | Result |
|---|---|
| Package provenance | [KiCad 9 Ubuntu archive](https://launchpad.net/~kicad/+archive/ubuntu/kicad-9.0-releases), Jammy amd64. Verified the signed archive index against Launchpad fingerprint FDA854F61C4D0D9572BB95E5245D5502FAD7A805, then checked package SHA-256 values. Missing Ubuntu libraries were checked against the local apt package index. |
| KiCad CLI and pcbnew | Both report 9.0.9. System Python 3.10 loads wxPython 4.2.0 in this environment. |
| Libraries | 223 symbol files and 15,415 footprint files. Individual STEP models come from [KiCad 9.0.9](https://gitlab.com/kicad/libraries/kicad-packages3D/-/tree/9.0.9) as needed. The complete 3D library is not installed. |
| CLI exercises | Used a copy of the bundled KiCad 6 StickHub sample. ERC and DRC with schematic parity produced reports. Schematic PDF, netlist, BOM, Gerbers, drill, placement CSV, rendered PNG and board-only STEP exports ran successfully. |
| Limits of test | The legacy sample reported violations, including old library links. This exercise tested execution only. It gives no electrical, mechanical or manufacturing clearance to ReGearArm. |
| Router | Native KiCad 9 Python and CLI are available. The separate cad nightly router is absent. The two-layer workflow can use pcbnew without it. |

## Local launch commands

Run from a shell. The launcher selects the private libraries only for the child process.

```bash
~/.local/bin/regear-kicad9 --cli version
~/.local/bin/regear-kicad9 --python -c 'import pcbnew; print(pcbnew.Version())'
~/.local/bin/regear-kicad9
```

When a KiCad 9 project is ready, supply its .kicad_pro path to the launcher. Keep the existing KiCad 6 desktop shortcut for older files.
