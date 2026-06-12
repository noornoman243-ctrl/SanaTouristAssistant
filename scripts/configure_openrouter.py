import os
import sys
from pathlib import Path

try:
    from dotenv import set_key, load_dotenv
except Exception:
    set_key = None
    load_dotenv = None


def write_env(key_value: str):
    env_path = Path('.') / '.env'
    # write to .env
    with env_path.open('a', encoding='utf-8') as f:
        f.write(f"OPENROUTER_API_KEY={key_value}\n")
    print(f"Wrote OPENROUTER_API_KEY to {env_path}\nRestart your shell or set $env:OPENROUTER_API_KEY in PowerShell to use immediately.")


def main():
    if len(sys.argv) < 2:
        print('Usage: python scripts/configure_openrouter.py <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>')
        sys.exit(1)
    key = sys.argv[1].strip()
    if not key:
        print('Empty key provided')
        sys.exit(1)

    # Prefer using python-dotenv if available to update .env safely
    if set_key and load_dotenv:
        env_path = Path('.') / '.env'
        load_dotenv(override=False)
        set_key(str(env_path), 'OPENROUTER_API_KEY', key)
        print(f'Successfully set OPENROUTER_API_KEY in {env_path}')
    else:
        write_env(key)

    # Optionally persist using setx on Windows
    if os.name == 'nt':
        try:
            import subprocess
            subprocess.run(['setx', 'OPENROUTER_API_KEY', key], check=True)
            print('Persisted OPENROUTER_API_KEY via setx (requires new shell to take effect).')
        except Exception as e:
            print('Could not persist via setx:', e)


if __name__ == '__main__':
    main()
