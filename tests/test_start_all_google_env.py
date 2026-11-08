from pathlib import Path


def test_start_all_loads_google_credentials_without_printing_values():
    script = (Path(__file__).parents[1] / "start-all.ps1").read_text(encoding="utf-8")
    lines = script.splitlines()

    assert 'Join-Path $PSScriptRoot ".env"' in script
    assert "$env:GOOGLE_MAPS_KEY = $googleEnvValue" in script
    assert "$env:GOOGLE_MAPS_SIGNING_SECRET = $googleEnvValue" in script
    assert 'Write-Host "Ban do Google: bat"' in script
    assert (
        'Write-Host "Ban do Google: tat (thieu GOOGLE_MAPS_KEY / '
        'GOOGLE_MAPS_SIGNING_SECRET trong .env)" -ForegroundColor Yellow'
    ) in script
    output_lines = [line for line in lines if "Write-Host" in line]
    assert all("$googleEnvValue" not in line for line in output_lines)

