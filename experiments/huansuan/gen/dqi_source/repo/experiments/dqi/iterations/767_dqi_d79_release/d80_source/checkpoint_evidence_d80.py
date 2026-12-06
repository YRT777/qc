"""Copy small diagnostic receipts into the tracked D80 evidence directory."""
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
for trial in sorted((HERE / 'work/components').glob('*')):
    target = HERE / 'evidence/components' / trial.name
    for filename in ('launch.json', 'returncode.json', 'component.log', 'config.json'):
        source = trial / filename
        if source.is_file():
            target.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target / filename)
    for source in sorted((trial / 'source').glob('*.json')):
        if source.stat().st_size <= 200_000:
            target.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target / source.name)
for trial in sorted((HERE / 'work/trials').glob('*')):
    target = HERE / 'evidence/trials' / trial.name
    for filename in ('receipt.json', 'source_config.json', 'endpoint_config.json', 'native.json', 'source.log', 'endpoint.log'):
        source = trial / filename
        if source.is_file() and source.stat().st_size <= 200_000:
            target.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target / filename)
    for source in (trial / 'programs').glob('*.py'):
        frozen = HERE / 'evidence/programs' / trial.name
        frozen.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, frozen / source.name)
    for source in (trial / 'cache/backbone').glob('failed*.json'):
        if source.stat().st_size <= 200_000:
            target.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target / source.name)
