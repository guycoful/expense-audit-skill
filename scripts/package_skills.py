"""Build portable skill ZIPs from a strict allowlist; never package case data."""
from pathlib import Path
import zipfile
import argparse

ROOT = Path(__file__).resolve().parents[1]


def package(name, base, files, suffix=''):
    output = ROOT / 'dist' / f'{name}{suffix}.zip'
    output.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(output, 'x', zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(set(files)):
            if file.is_symlink() or '__pycache__' in file.parts:
                raise ValueError(f'Unexpected package path: {file}')
            archive.write(file, f'{name}/{file.relative_to(base).as_posix()}')
        archive.write(ROOT / 'LICENSE', f'{name}/LICENSE')
    print(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suffix', default='', help='Version suffix, such as -v2; preserves previous packages')
    args = parser.parse_args()
    if any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in args.suffix):
        parser.error('Suffix must contain only letters, digits, hyphens or underscores')
    base = ROOT / 'skills/cashflow-analysis'
    files = [base / 'SKILL.md', base / 'agents/openai.yaml']
    for folder, patterns in [('references', ['*.md']), ('scripts', ['*.py']),
                             ('examples', ['*.md', '*.csv', '*.json'])]:
        for pattern in patterns:
            files.extend((base / folder).glob(pattern))
    package('cashflow-analysis', base, files, args.suffix)
    files = [ROOT / 'SKILL.md']
    files.extend((ROOT / 'references').glob('*.md'))
    files.extend((ROOT / 'references').glob('*.py'))
    package('expense-audit', ROOT, files, args.suffix)


if __name__ == '__main__':
    main()
