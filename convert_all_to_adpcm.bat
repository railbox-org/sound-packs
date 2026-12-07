@echo off
for /d %%F in (*) do (
    if not "%%~nxF"=="_mappings" (
        if not "%%~nxF"=="_scripts" (
            echo.
            echo Converting folder: %%~nxF
            python _scripts/wave_convert.py "%%F" --otype adpcm --rate all
        )
    )
)
pause