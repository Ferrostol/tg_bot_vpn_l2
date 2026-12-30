from telebot import TeleBot

import database
import server
import models
import config


def start_program():
    database.create_all_tables()
    # Добавление текущего сервера в список серверов
    if database.get_count_servers() == 0:
        database.add_server('main', 'localhost', None, True)
    curr_server = [el for el in database.get_all_servers() if el.main][-1]

    # Проверка добавления текущих vpn пользователей
    if database.get_count_vpn_users() == 0:
        password = server.get_current_users_vpn()
        if len(password) > 0:
            for passw in password:
                database.add_vpn_user(passw[0], passw[1], curr_server, passw[2])


def check_enable_user(user_id, username):
    enabled = database.get_enable_user(user_id)
    if enabled is None:
        database.add_tg_user(user_id, username, models.Role.user, False)
        return False
    elif enabled:
        return True
    return False


def export_data(mode: int, bot, chat_id):
    if mode == 1:  # Выгружаем БД бота
        with open(config.database_file, 'rb') as f:
            bot.send_document(chat_id, f)
        return

    import io
    from pathlib import Path
    import zipfile
    def build_zip_in_memory(files: list[str | Path]) -> io.BytesIO:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            for file_path in files:
                path = Path(file_path)
                if path.is_file():
                    zf.write(path, arcname=path.name)
        buf.seek(0)
        return buf
    path_ = config.ikev2_db_path
    files = [f'{path_}/cert9.db', f'{path_}/key4.db', f'{path_}/pkcs11.txt']
    if mode == 0:
        files.append(config.database_file)
    archive = build_zip_in_memory(files)
    file_name = 'all_data.zip' if mode == 0 else 'ikev2.zip'
    bot.send_document(
        chat_id=chat_id,
        document=archive,
        visible_file_name=file_name
    )

def import_data(mode: int, bot, message):
    if mode == 1:
        file_info = bot.get_file(message.document.file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        with open(config.database_file, 'wb') as f:
            f.write(downloaded_file)
        server.write_users_to_file(database.get_all_vpn_users(enabled=True))
        server.restart_bot(bot)
        return
    import io
    import zipfile
    doc = message.document
    filename = (doc.file_name or "").lower()

    if not filename.endswith(".zip"):
        return "Пришлите архив в формате .zip"

    # Ограничение Bot API на скачивание ботом — до 20 МБ
    if doc.file_size and doc.file_size > 20 * 1024 * 1024:
        return "Файл больше 20 МБ — бот не сможет его скачать."
    path_ = config.ikev2_db_path
    RULES = {
        "users.db": config.database_file,
        "cert9.db": f'{path_}/cert9.db',
        "key4.db": f'{path_}/key4.db',
        "pkcs11.txt": f'{path_}/pkcs11.txt',
    }
    try:
        file_info = bot.get_file(doc.file_id)
        archive_bytes = bot.download_file(file_info.file_path)
        saved_count = 0

        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                if mode == 2 and info.filename.lower() == 'users.db':
                    continue
                target_path = RULES.get(info.filename.lower())

                with zf.open(info) as src, open(target_path, "wb") as dst:
                    dst.write(src.read())
                saved_count += 1
        if mode == 0:
            server.write_users_to_file(database.get_all_vpn_users(enabled=True))
            server.restart_bot(bot)
            # TODO: Надо добавить перезагрузку ipsec
        return f"Готово, сохранено файлов: {saved_count}"

    except zipfile.BadZipFile:
        return "Похоже, архив повреждён или это не ZIP."
    except Exception as e:
        return f"Ошибка при обработке: {e}"
