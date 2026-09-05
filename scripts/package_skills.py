"""Build portable skill ZIPs from a strict allowlist; never package case data."""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def package(name, base, files):
    output = ROOT / 'dist' / f'{name}.zip'
    output.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(output, 'x', zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(set(files)):
            if file.is_symlink() or '__pycache__' in file.parts:
                raise ValueError(f'Unexpected package path: {file}')
            archive.write(file, f'{name}/{file.relative_to(base).as_posix()}')
        archive.write(ROOT / 'LICENSE', f'{name}/LICENSE')
    print(output)


def main():
    base = ROOT / 'skills/cashflow-analysis'
    files = [base / 'SKILL.md', base / 'agents/openai.yaml']
    for folder, patterns in [('references', ['*.md']), ('scripts', ['*.py']),
                             ('examples', ['*.md', '*.csv', '*.json'])]:
        for pattern in patterns:
            files.extend((base / folder).glob(pattern))
    package('cashflow-analysis', base, files)
    files = [ROOT / 'SKILL.md']
    files.extend((ROOT / 'references').glob('*.md'))
    files.extend((ROOT / 'references').glob('*.py'))
    package('expense-audit', ROOT, files)


if __name__ == '__main__':
    main()
