import sys
import subprocess

VERSION_FILE = "VERSION"

def get_current_version():
    with open(VERSION_FILE, "r") as f:
        return f.read().strip()

def write_version(version):
    with open(VERSION_FILE, "w") as f:
        f.write(version + "\n")

def bump_version(version, part="patch"):
    major, minor, patch = map(int, version.split("."))
    if part == "major":
        major += 1
        minor = 0
        patch = 0
    elif part == "minor":
        minor += 1
        patch = 0
    else:  # patch
        patch += 1
    return f"{major}.{minor}.{patch}"

def run_git_command(args):
    result = subprocess.run(["git"] + args, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Git command error: {' '.join(args)}")
        print(result.stderr)
        sys.exit(1)
    return result.stdout.strip()

def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("major", "minor", "patch"):
        print("Usage: python bump_version.py [major|minor|patch]")
        sys.exit(1)

    bump_part = sys.argv[1]
    current_version = get_current_version()
    new_version = bump_version(current_version, bump_part)

    print(f"Bumping version: {current_version} -> {new_version}")

    write_version(new_version)

    # Add and commit the VERSION file
    run_git_command(["add", VERSION_FILE])
    run_git_command(["commit", "-m", f"Bump version to {new_version}"])

    # Create annotated git tag
    tag_name = f"v{new_version}"
    run_git_command(["tag", "-a", tag_name, "-m", f"Release version {new_version}"])

    # Push commit and tags
    run_git_command(["push", "origin", "main"])
    run_git_command(["push", "origin", "--tags"])

    print(f"Version bumped and pushed with tag {tag_name}!")

if __name__ == "__main__":
    main()


### command to run: python bump_version.py patch or instead of patch use major or minor
### This script will bump the version in the VERSION file, commit the change, and create a git tag for the new version.
### Make sure to have the VERSION file in the same directory as this script with the initial version (e.g., "0.1.0").
### Also ensure that you have git initialized in your project directory and the remote origin set up.
### The script assumes that the main branch is named "main". If your main branch has a different name, you should
### modify the script accordingly.