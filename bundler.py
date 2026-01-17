import os

# 1. Configuration Settings
EXTENSIONS = {'.py', '.js', '.html', '.css', '.java', '.cpp', '.h', '.ts', '.jsx', '.tsx'}
OUTPUT_FILE = 'ProjektiCodebase.txt'

# 2. Exclusion Lists
# Directories commonly created by tools/IDEs (e.g., node_modules, virtual envs, build output)
EXCLUDED_DIRS = {
    '.git', '.svn', '.venv', 'venv', 'env', 
    'node_modules', 'dist', 'build', 'out', 
    '__pycache__', '.idea', '.vscode'
}

# Files that are often auto-generated (e.g., lock files, compiled assets)
EXCLUDED_FILES = {
    'package-lock.json', 'yarn.lock', 'Procfile',
    'requirements.txt', 'Pipfile.lock', 'Manifest.in'
}


with open(OUTPUT_FILE, 'w', encoding='utf-8') as outfile:
    for root, dirs, files in os.walk("."):
        
        # --- FIX 1: Filter out generated/temporary directories ---
        # Modify 'dirs' in place to skip unwanted directories in subsequent walks
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in EXCLUDED_DIRS]
        
        for file in files:
            file_path = os.path.join(root, file)
            file_ext = os.path.splitext(file)[1]
            
            # --- FIX 2: Filter out generated files by name ---
            if file in EXCLUDED_FILES:
                continue
            
            # 3. Process the file if the extension matches
            if file_ext in EXTENSIONS:
                outfile.write(f"\n\n--- START OF FILE: {file_path} ---\n\n")
                try:
                    # 'r' for reading, 'utf-8' for broad compatibility
                    with open(file_path, 'r', encoding='utf-8') as infile:
                        outfile.write(infile.read())
                except Exception as e:
                    # Handles files that might be corrupted or have strange encodings
                    outfile.write(f"Error reading file: {e}")