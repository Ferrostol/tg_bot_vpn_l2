import shutil
import re
import subprocess
import os


import config
from config import set_key_env
import models


def get_all_processes(server=None):
    try:
        result = subprocess.run(f'/usr/bin/tdbdump {config.tdb_file_ppp}', shell=True, capture_output=True, text=True)
        processes = []
        for line in result.stdout.split('\n'):
            if 'PEERNAME' in line:
                payload = re.search(r'"(.*)"', line).group(1)
                payload = payload.replace("\\00", "").replace("\x00", "")
                data = dict(item.split("=", 1) for item in payload.split(";") if "=" in item)
                processes.append(
                    (
                        data.get("PPPD_PID"),
                        data.get("IPREMOTE"),
                        data.get("PEERNAME")
                    )
                )
        return processes
    except Exception as e:
        return str(e)


def delete_session(server=None, username=None):
    try:
        # Выполнение команды ps с grep
        result = get_all_processes()
        # Поиск строк, содержащих xl2tpd и IP-адрес
        processes = [info for info in result if info[2] == username or username is None]
        for proc in processes:
            subprocess.run(f'/usr/bin/kill {proc[0]}', shell=True, capture_output=True, text=True)
        if not config.multi_connect:
            if username is None:
                subprocess.run(f'/usr/bin/rm -f /var/locks/*.lock', shell=True, capture_output=True, text=True)
            else:
                subprocess.run(f'/usr/bin/rm -f /var/locks/{username}.lock', shell=True, capture_output=True, text=True)
        return True
    except Exception:
        return False

def write_users_to_file(users: list[models.VpnUser] = [], server: models.Server|None=None):
    try:
        # Открываем файл для записи
        with open(config.output_file, 'w') as file:
            # Записываем данные пользователей в файл
            for usr in users:
                if usr.combine:
                    file.write(f'"{usr.username}" l2tpd "{usr.password}" * #COMB\n')
                else:
                    file.write(f'"{usr.username}" l2tpd "{usr.password}" *\n')
        return None
    except Exception as e:
        print(e)
        return e


def edit_multi_connect(enabled: bool):
    config.load_env()
    vpn_all: bool = True # Проверяем надо ли что-то менять в настройках сервера
    env = enabled == config.multi_connect

    vpn_config: bool = open(config.multi_connect_conf).read().strip() == "yes"

    if vpn_config != enabled:
        open(config.multi_connect_conf, "w").write('yes' if enabled else 'no')
        delete_session()
        vpn_all = False

    if config.multi_connect != enabled:
        set_key_env(config.multi_connect_key, 'Y' if enabled else 'N')
        vpn_all = False

    if not os.path.exists('/var/locks'):
        os.mkdir("/var/locks")
        os.chmod('/var/locks', 0o777)

    if vpn_all:
        if env:
            return 'Уже включен' if enabled else 'Уже выключен'
        elif not env:
            return 'Уже включен, просто был не изменен конфиг' if enabled else 'Уже выключен, просто был не изменен конфиг'
    return None


def update_bot(bot):
    # Выполняется обновление библиотеки используемой в боте и самого бота(обновление затрагивает только код)
    tmp_bot_path = 'tmp_bot'
    if os.path.exists('butnlib'):
        subprocess.run('/usr/bin/git -C butnlib fetch && /usr/bin/git -C butnlib pull', shell=True, capture_output=True, text=True)
    if not os.path.exists(tmp_bot_path):
        subprocess.run(f'/usr/bin/git clone https://github.com/Ferrostol/tg_bot_vpn_l2.git {tmp_bot_path}', shell=True, capture_output=True, text=True)
    if os.path.exists(tmp_bot_path):
        directory = '.'
        exclude = {".env", "butnlib", "venv", "others", tmp_bot_path}
        for item in os.listdir(directory):
            if item in exclude:
                continue
            path = os.path.join(directory, item)
            # Для реального удаления раскомментировать:
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
        shutil.copytree(f"{tmp_bot_path}/main_bot", directory, dirs_exist_ok=True)
        shutil.rmtree(tmp_bot_path)
    restart_bot(bot)

def restart_bot(bot):
    bot.stop_polling()
    exit()

def get_ipsec_key():
    with open(config.ipsec_file, 'r') as file:
        text = file.read()
    matches = re.findall(r':\s*PSK\s+(?:"([^"]+)"|([^\s"\n]+))', text, flags=re.IGNORECASE)
    keys = [m[0] or m[1] for m in matches]
    for i, key in enumerate(keys, 1):
        return key
    return None


def get_current_users_vpn():
    with open(config.output_file, 'r') as file:
        lines = file.readlines()
        users = []
        for passw in lines:
            info = passw.split()
            if info[1] == "l2tpd":
                users.append((
                    info[0].strip('"'),
                    info[2].strip('"'),
                    info[4] == "#COMB" if len(info) > 4 else False
                ))
        return users