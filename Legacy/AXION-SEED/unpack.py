"""Extract all '# FILE: <path>' fenced code blocks from a Markdown file into the current directory."""
import pathlib, re, sys

def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python3 unpack.py <markdown_file>", file=sys.stderr)
        sys.exit(1)
    text = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
    pattern = re.compile(r"```[a-zA-Z0-9_-]*\n# FILE: ([^\n]+)\n(.*?)```", re.DOTALL)
    count = 0
    for rel_path, body in pattern.findall(text):
        rel = rel_path.strip()
        if rel == "unpack.py":
            continue
        dest = pathlib.Path(rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(body, encoding="utf-8")
        if dest.suffix == ".sh":
            dest.chmod(0o755)
        count += 1
        print(f"wrote {dest}")
    print(f"Unpacked {count} files.")

if __name__ == "__main__":
    main()
