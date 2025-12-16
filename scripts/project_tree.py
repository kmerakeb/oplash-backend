import os

EXCLUDED_DIRS = {
    "migrations",
    "__pycache__",
    ".git",
    ".idea",
    ".vscode",
    "venv",
    "env",
    'static',
    'scripts',
    'oplash-env',
    'quiz-env',
    'quizenv',
    'staticfiles',
    'theme',
    'templates',
    'chroma_db',
    'logs',
    'media',
    '.github',
    'nanoid',
    
    ".DS_Store"
}

EXCLUDED_FILES = {
    ".pyc",
}

def is_excluded_dir(dirname):
    return dirname in EXCLUDED_DIRS

def is_excluded_file(filename):
    return any(filename.endswith(ext) for ext in EXCLUDED_FILES)

def print_tree(start_path, prefix=""):
    items = sorted(os.listdir(start_path))
    items = [
        item for item in items
        if not is_excluded_dir(item)               # exclude directories
        and not is_excluded_file(item)             # exclude files
        and not item.startswith('.')               # exclude hidden files
    ]

    for index, item in enumerate(items):
        path = os.path.join(start_path, item)
        connector = "└── " if index == len(items)-1 else "├── "

        print(prefix + connector + item)

        if os.path.isdir(path):
            extension = "    " if index == len(items)-1 else "│   "
            print_tree(path, prefix + extension)

if __name__ == "__main__":
    root = os.path.dirname(os.path.abspath(__file__))
    print(f"Project Tree for: {root}\n")
    print_tree(root)
