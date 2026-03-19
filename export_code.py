import os

def collect_project_data(output_file="project_summary.txt"):
    # Список папок, которые нужно игнорировать
    EXCLUDE_DIRS = {'.git', '.venv', 'venv', '__pycache__', '.idea', '.vscode'}
    
    with open(output_file, "w", encoding="utf-8") as f:
        # 1. Записываем структуру папок
        f.write("=== СТРУКТУРА ПРОЕКТА (только .py файлы) ===\n")
        for root, dirs, files in os.walk("."):
            # Фильтруем папки на лету
            dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS and not d.startswith('.')]
            
            py_files = [file for file in files if file.endswith(".py")]
            if not py_files and not dirs: continue # Пропускаем пустые ветки без кода
            
            level = root.replace(".", "").count(os.sep)
            indent = " " * 4 * level
            f.write(f"{indent}{os.path.basename(root)}/\n")
            
            sub_indent = " " * 4 * (level + 1)
            for file in py_files:
                f.write(f"{sub_indent}{file}\n")
        
        f.write("\n" + "="*50 + "\n\n")

        # 2. Собираем код из .py файлов
        f.write("=== СОДЕРЖИМОЕ ФАЙЛОВ ===\n")
        for root, dirs, files in os.walk("."):
            dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS and not d.startswith('.')]
            
            for file in files:
                # Пропускаем всё, кроме .py, а также сам скрипт и файл вывода
                if file.endswith(".py") and file != os.path.basename(__file__) and file != output_file:
                    file_path = os.path.join(root, file)
                    f.write(f"\n{'='*20}\nФАЙЛ: {file_path}\n{'='*20}\n\n")
                    try:
                        with open(file_path, "r", encoding="utf-8") as code_file:
                            f.write(code_file.read())
                    except Exception as e:
                        f.write(f"Ошибка чтения файла: {e}")
                    f.write("\n")

if __name__ == "__main__":
    collect_project_data()
    print(f"Готово! Весь код собран в файл project_summary.txt")
