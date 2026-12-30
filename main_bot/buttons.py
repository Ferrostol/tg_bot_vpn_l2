from prettytable import PrettyTable, TableStyle

# Подключаем самописную библиотеку для кнопок
from butnlib.buttons import ButtonFixed, ButtonCustoms, ButtonWork, BaseButton, ButtonWorkFixed, ButtonWorkCustoms
from butnlib.botLogic import Result

# Модули бота
import database
import server
import config
import logic
import models


# Для создания рекурсивных функций
def make_recursive_lambda(template):
    return (lambda f: lambda *args: template(f(f), *args))(
           lambda f: lambda *args: template(f(f), *args))


def get_table_str(head: list, data: list):
    table = PrettyTable()
    table.field_names = head  # Установка заголовков столбцов
    for row in data:
        table.add_row(row)
    table.set_style(TableStyle.MARKDOWN)
    return table.get_string()


def check_admin(chat_id: int):
    return database.get_role_user(tg_user_id=chat_id) == models.Role.admin

start_buttons = ButtonFixed(key='start', caption='Начало', text='Выберите действие', buttons=[
    ButtonFixed(key='admin_tg', caption='Админ TG', text='Выберите действие', can_back=True, visible=lambda chat_id: check_admin(chat_id), buttons=[
        ButtonCustoms(key='unlock', caption='Дать доступ пользователю TG', text='Выберите пользователя для разблокировки', can_back=True,
               def_for_buttons=lambda key, *args: [
                   ButtonWork(key=el.telegram_user_id, caption=el.username, work_def=(lambda usr=el: (
                       lambda self_btn, chat_id, *arg: (
                           Result(self_btn.get_prev_button(chat_id=chat_id, two_up=True),
                                  "Пользователь разблокирован"
                                  if type(database.enable_user_tg(usr, True)) != type(Exception)
                                  else f"Ошибка при разблокировке пользователя {usr.username}")
                       )))())
                   for el in database.get_all_tg_username(enabled=False)
               ], analyze=lambda x, *args: None if len(database.get_all_tg_username(enabled=False)) > 0 else Result(x.prev_button, 'Пользователей нет')),

        ButtonCustoms(key='delete', caption='Удалить пользователя TG', text='Выберите пользователя для удаления', can_back=True,
               def_for_buttons=lambda key, *args: [
                   ButtonWork(key=el.telegram_user_id, caption=el.username, is_work=True, work_def=(lambda usr=el: (
                       lambda self_btn, chat_id, *arg: (
                           Result(self_btn.get_prev_button(chat_id=chat_id, two_up=True),
                                  "Пользователь удален"
                                  if type(database.delete_tg_user(usr)) != type(Exception)
                                  else f"Ошибка при удалении пользователя {usr.username}")
                       )))())
                   for el in database.get_all_tg_username()
               ], analyze=lambda x, *args: None if len(database.get_all_tg_username()) > 0 else Result(x.prev_button, 'Пользователей нет')),

        ButtonCustoms(key='lock', caption='Заблокировать пользователя TG', text='Выберите пользователя для блокировки', can_back=True,
               def_for_buttons=lambda key, *args: [
                   ButtonWork(key=el.telegram_user_id, caption=el.username, is_work=True, work_def=(lambda usr=el: (
                       lambda self_btn, chat_id, *arg: (
                           Result(self_btn.get_prev_button(chat_id=chat_id, two_up=True),
                                  "Пользователь заблокирован"
                                  if type(database.enable_user_tg(usr, False)) != type(Exception)
                                  else f"Ошибка при блокировке пользователя {usr.username}")
                       )))())
                   for el in database.get_all_tg_username(enabled=True)
               ], analyze=lambda x, *args: None if len(database.get_all_tg_username(enabled=True)) > 0 else Result(x.prev_button, 'Пользователей нет')),

        ButtonWork(key='show_users', caption='Посмотреть пользователей TG', can_back=True, parse_mode="markdown",
               work_def=lambda self, chat_id, *arg: (
                   Result(self.prev_button, "Список пользователей пуст")
                   if not len(data := (database.get_all_tg_username()))
                   else Result(self, get_table_str(['USR_ID', 'NAME', 'ROLE', 'ENABLED'], [[usr.telegram_user_id, usr.username, usr.role.value, int(usr.enabled)] for usr in data]))
                )),
        ButtonWork(key='show_usrs_tg', caption='Посмотреть привязанные к пользователю логины(таблица всех)', can_back=True, parse_mode="markdown",
                   work_def=lambda self, chat_id, *arg: (
                       Result(self.prev_button, "Отсутствует информация для вывода")
                       if not len(data := [(usr_tg, usr) for usr_tg in database.get_all_tg_username() for usr in database.get_my_account(usr_tg.telegram_user_id)])
                       else Result(self, get_table_str(['TG_NAME', 'NAME', 'ON_VPN', 'ON_TG', 'TG_ID'], [
                           [usr_tg.username, usr.username, int(usr.status), int(usr_tg.enabled), usr_tg.telegram_user_id] for usr_tg, usr in data]))
                   )),
        ButtonCustoms(key='sh_us_tg', caption='Посмотреть привязанные к пользователю логины(по пользователям)', can_back=True,
                def_for_buttons=lambda self, chat_id, *args: [
                    ButtonWork(key=f'usr_{tg_usr.id}', caption=tg_usr.username, can_back=True, parse_mode="markdown",
                        work_def=lambda self, chat_id, *args, tg_usr=tg_usr: (
                            Result(self.prev_button, "У пользователя отсутствуют привязанные логины")
                            if not len(data := database.get_my_account(tg_usr.telegram_user_id))
                            else Result(self, get_table_str(['NAME', 'ON_VPN'], [[usr.username, int(usr.status)] for usr in data]))
                        )
                    ) for tg_usr in database.get_all_tg_username()
                ], analyze=lambda x, *args: None if len(database.get_all_tg_username()) > 0 else Result(x.prev_button, 'Пользователей нет'))
    ]),

    ButtonCustoms(key='admin_serv', caption='Админ VPN серверов', text='Выберите сервер', visible=lambda chat_id: check_admin(chat_id), can_back=True, get_first_if_one=True,
           def_for_buttons= lambda *args: [
               ButtonFixed(key=f'srv_{srv.id}', caption=srv.name, text=f'Сервер {srv.name}', can_back=True, buttons=[
                   *[
                       ButtonWork(key=f'add_user_vpn_{ind}', caption=cap, can_back=True,
                          work_def=lambda self, chat_id, *arg, server_id=srv, indx=ind: Result(
                              self, 'Введите имя нового пользователя', make_recursive_lambda(lambda self_func, login, *args_1: (
                                  Result(BaseButton.get_buttons(start_buttons, chat_id, self.keys_search),'Ошибка создания пользователя')
                                  if not check_admin(chat_id)
                                  else Result(self, "Введите пароль для пользователя", make_recursive_lambda(lambda self_func_pass, password, *args_2: (
                                      Result(BaseButton.get_buttons(start_buttons, chat_id, self.keys_search), 'Ошибка создания пользователя')
                                      if not check_admin(chat_id)
                                      else Result(self.prev_button, f'Пользователь создан\nЛогин:{login}\nПароль:{password}\nОбщий ключ:{server.get_ipsec_key()}')
                                      if (
                                          database.add_vpn_user(login, password, server_id, indx),
                                          server.write_users_to_file(database.get_all_vpn_users(server=server_id, enabled=True), server=server_id),
                                          len([el for el in database.get_all_vpn_users(server=server_id) if el.username == login])
                                      )[-1] > 0
                                      else Result(self.prev_button, "Пользователь не создан")
                                  )))
                                  if len([el for el in (database.get_all_vpn_users(server=server_id) or []) if el.username == login]) == 0
                                  else Result(self, "Такой пользователь уже существует. Введите имя нового пользователя", self_func)
                              ))
                          ))
                       for ind, cap in ((0, 'Добавить пользователя VPN'), (1, 'Добавить сквозного пользователя VPN'))
                   ],

                   ButtonCustoms(key='unlock_vpn', caption='Разблокировать пользователя VPN', text='Выберите пользователя для разблокировки', can_back=True,
                          def_for_buttons=lambda key, *args_1, server_id=srv: [
                                  ButtonWork(key=el.id, caption=el.username, work_def=(lambda el0=el: (
                                  lambda self_btn, chat_id, *arg: (
                                      Result(self_btn.get_prev_button(chat_id=chat_id, two_up=True),
                                             f"Ошибка при разблокировки пользователя {el0.username}"
                                             if type(database.enable_user_vpn(el0, True)) == type(Exception)
                                             else "Пользователь разблокирован"
                                             if (err := server.write_users_to_file(database.get_all_vpn_users(server=server_id, enabled=True), server=server_id.id)) is None
                                             else f"Ошибка при разблокировки пользователя {el0.username}. Ошибка {err}")
                                  )))())
                              for el in database.get_all_vpn_users(server=server_id, enabled=False)
                          ], analyze=lambda x, *args_1, server_id=srv: None if len(database.get_all_vpn_users(server=server_id, enabled=False)) > 0 else Result(x.prev_button, 'Пользователей нет')),

                   ButtonCustoms(key='lock_vpn', caption='Заблокировать пользователя VPN', text='Выберите пользователя для блокировки', can_back=True,
                          def_for_buttons=lambda key, *args_1, server_id=srv: [
                              ButtonWork(key=el.id, caption=el.username, work_def=(lambda el0=el: (
                                  lambda self_btn, chat_id, *arg: (
                                      Result(self_btn.get_prev_button(chat_id=chat_id, two_up=True),
                                             f"Ошибка при блокировке пользователя {el0.username}"
                                             if type(database.enable_user_vpn(el0, False)) == type(Exception)
                                             else "Пользователь заблокирован"
                                             if (err := server.write_users_to_file(database.get_all_vpn_users(enabled=True), server=server_id.id)) is None
                                             else f"Ошибка при блокировке пользователя {el0.username}. Ошибка {err}")
                                  )))())
                              for el in database.get_all_vpn_users(server=server_id, enabled=True)
                          ], analyze=lambda x, *args_1, server_id=srv: None if len(database.get_all_vpn_users(server=server_id, enabled=True)) > 0 else Result(x.prev_button, 'Пользователей нет')),

                   ButtonCustoms(key='delete_vpn', caption='Удалить пользователя VPN', text='Выберите пользователя для удаления', can_back=True,
                          def_for_buttons=lambda key, *args_1, server_id=srv: [
                              ButtonWork(key=el.id, caption=el.username, work_def=(lambda usr=el: (
                                  lambda self_btn, chat_id, *arg: (
                                      Result(self_btn.get_prev_button(chat_id=chat_id, two_up=True),
                                             f"Ошибка при удалении пользователя {usr.username}"
                                             if type(database.delete_vpn_user(usr)) == type(Exception)
                                             else "Пользователь удален"
                                             if (err := server.write_users_to_file(database.get_all_vpn_users(enabled=True), server=server_id.id)) is None
                                             else f"Пользователь удален. Ошибка при обновлении файла с доступами. Ошибка {err}")
                                  )))())
                              for el in (database.get_all_vpn_users(server=server_id) or [])
                          ], analyze=lambda x, *args_1, server_id=srv: None if len(database.get_all_vpn_users(server=server_id)) > 0 else Result(x.prev_button, 'Пользователей нет')),

                   ButtonWork(key='del_all_ses', caption='Удалить все сессии',
                          work_def=lambda self, *arg, server_id=srv.id: Result(
                              self.prev_button,
                              'Все сессии удалены' if server.delete_session(server=server_id) else 'Ошибка удаления сессий'
                          )),
                   ButtonWorkFixed(key='show_all_ses', caption='Посмотреть текущие сессии', can_back=True, parse_mode="markdown",
                          work_def=lambda self, chat_id, *arg, server_id=srv: (
                              Result(self.prev_button, "Список сессий пуст")
                              if not len((data := server.get_all_processes(server=server_id.id)))
                              else Result(self, get_table_str(['PID', 'Local IP', 'Name'], data))
                          ), buttons=[
                           ButtonWork(key='reload', caption='Обновить', can_back=True, parse_mode="markdown",
                                  work_def=lambda self, *arg: self.prev_button.work_def(self.prev_button, *arg))
                       ]),
                   ButtonWorkFixed(key='vpn_users', caption='Посмотреть пользователей VPN', can_back=True, parse_mode="markdown",
                          work_def=lambda self, chat_id, *arg, server_id=srv: (
                              Result(self.prev_button, "Список пользователей пуст")
                              if not len((data := (database.get_all_vpn_users(server=server_id) or [])))
                              else Result(self, get_table_str(['USR', 'PASSWORD', 'STATUS', 'COMBINE'], [(el.username, el.password, int(el.status), int(el.combine)) for el in data]))
                          ))
               ]) for srv in (database.get_all_servers() or [])
           ], analyze=lambda x, chat_id, *args: None if (database.get_count_servers() or 0) > 0 else Result(x.get_prev_button(chat_id=chat_id), 'Отсутствуют сервера VPN')),

    ButtonFixed(key='settings', caption='Настройки', text='Выберите действие', visible=lambda chat_id: check_admin(chat_id), can_back=True, buttons= [
        ButtonCustoms(key='multi_connect', caption='1 user != 1 session', text='Изменение', can_back=True, def_for_buttons= lambda *args : [
            ButtonFixed(key='enable', caption='Выключить' if config.multi_connect else 'Включить', text='Подтвердите', can_back=True, buttons=[
                ButtonWork(key=name, caption='Подтвердаю', visible=lambda *args_1, visibled=visible_: visibled,
                       work_def=(lambda enabled_=config.multi_connect: (
                           lambda self_btn, chat_id, *args_2: (
                               Result(
                                   self_btn.get_prev_button(chat_id=chat_id, two_up=True).get_prev_button(chat_id=chat_id),
                                   'Настройка изменена'
                                   if (err := server.edit_multi_connect(not enabled_)) is None
                                   else err
                               )
                           )))())
                for name, visible_ in zip(['on', 'off'], [not config.multi_connect, config.multi_connect])
            ])
        ]),
        ButtonFixed(key='update_bot', caption='Обновить бота(простое)', can_back=True, buttons=[
            ButtonWork(key='confirm', caption='100% Да', work_def= lambda self_btn, chat_id, bot, *args: server.update_bot(bot))
        ]),
        ButtonFixed(key='restart_bot', caption='Перезапустить бота', can_back=True, buttons=[
            ButtonWork(key='confirm', caption='100% Да', work_def= lambda self_btn, chat_id, bot, *args: server.restart_bot(bot))
        ]),
        ButtonFixed(key='db_exp_vpn', caption='Экпорт данных', can_back=True, buttons=[
            *[
                ButtonWork(key=key, caption=caption, can_back=True,
                    work_def=lambda self_btn, chat_id, bot, *args, mode=mode: (
                        Result(
                            self_btn.get_prev_button(chat_id=chat_id),
                            (logic.export_data(mode, bot, chat_id), 'Файл экспортирован')[-1]
                        )
                    )
                ) for key, caption, mode in (('all', 'Выгрузить все', 0), ('bot_bd', 'Выгрузка БД', 1), ('ikev2_bd', 'Выгрузка IKEV2 БД', 2))
            ]
        ]),
        ButtonFixed(key='db_imp_vpn', caption='Импорт данных', can_back=True, buttons=[
            *[
                ButtonWork(key=key, caption=caption, can_back=True,
                    work_def=lambda self_btn, chat_id, bot, *args, mode=mode: (
                        Result(self_btn, 'Пришлите файл', make_recursive_lambda(lambda self_func, _, __, message, *args_1: (
                            Result(self_btn, 'Некорректный файл', self_func)
                            if not message.document
                            else Result(self_btn, logic.import_data(mode, bot, message), self_func)
                        ))))
                ) for key, caption, mode in (('all', 'Загрузить все', 0), ('bot_bd', 'Загрузить БД', 1), ('ikev2_bd', 'Загрузить IKEV2 БД', 2))
            ]
        ]),
        ButtonFixed(key='update_file_users', caption='Обновить пользователей VPN', can_back=True, buttons=[
            ButtonWork(key='confirm', caption='100% Да', can_back=True, work_def= lambda self_btn, *args: (
                Result(self_btn, "Файл с пользователям обновлен"
                                  if (err := server.write_users_to_file(database.get_all_vpn_users(enabled=True))) is None
                                  else f"Ошибка при обновлении файла с доступами. Ошибка {err}")
            ))
        ])
    ]),

    ButtonWork(key='show_my_acc', caption='Посмотреть свои аккаунты', can_back=True, parse_mode="markdown",
           work_def=lambda self, chat_id, *arg: (
               Result(self.prev_button, "Список пользователей пуст")
               if len(data := database.get_my_account(chat_id)) == 0
               else Result(self, get_table_str(['USR', 'PASSWORD'], [(el.username, el.password) for el in data]))
           )),

    ButtonWork(key='connect_acc', caption='Привязать аккаунт', can_back=True,
           work_def=lambda self, chat_id, *arg: Result(
               self, 'Введите имя нового пользователя', make_recursive_lambda(lambda self_func, login, *args: (
                   Result(self, "Введите пароль для пользователя", make_recursive_lambda(lambda self_func_pass, password, *args_2: (
                       Result(self.prev_button, 'Аккаунт привязан к вам' if type(database.connect_tg_vpn(chat_id, data[0])) != type(Exception) else 'Ошибка привязки аккаунта')
                       if len((data := [el for el in database.get_all_vpn_users() if el.username == login and el.password == password])) > 0
                       else Result(self, "Неверные данные входа, начните заново", self_func)
                   )))
                   if len([el for el in database.get_my_account(chat_id) if el.username == login]) == 0
                   else Result(self, "Данный аккаунт уже привязан к вам", self_func)
               ))
           )),

    ButtonCustoms(key='unconnect_acc', caption='Отвязать аккаунт', text='Выберете аккаунт для отвязки', can_back=True,
           def_for_buttons=lambda key, chat_id, *args: [
               ButtonWork(key=el.username, caption=el.username,
                      work_def=(lambda el0=el.username: (
                          lambda self_btn, *arg: Result(self_btn.prev_button.prev_button,
                                                        f'Аккаунт отвязан'
                                                        if type(database.unconnect_user(chat_id, el0)) != type(Exception)
                                                        else f'Ошибка отвязки аккаунта')
                      ))())
               for el in (database.get_my_account(chat_id) or [])
           ], analyze=lambda x, chat_id, *args: None if len((database.get_my_account(chat_id) or [])) > 0 else Result(x.prev_button, 'У вас нет аккаунтов')),

    ButtonCustoms(key='del_my_ses', caption='Удалить свои сессии', text='Выберете аккаунт для которого необходимо сбросить сессии', can_back=True,
           def_for_buttons=lambda key, chat_id, *args: [
               ButtonWork(key=el.username, caption=el.username,
                      work_def=(lambda el0=el.username: (
                          lambda self_btn, *arg: Result(self_btn.prev_button.prev_button,
                                                        f'Все сессии {el0} удалены'
                                                        if server.delete_session(username=el0)
                                                        else f'Ошибка удаления {el0} сессий')
                      ))())
               for el in (database.get_my_account(chat_id) or [])
           ] + [
               ButtonWork(key='_all_session', caption='Все',
                      work_def=lambda self_btn, *arg: Result(self_btn.prev_button.prev_button,
                                                       '\n'.join([
                                                           f'Все сессии {el.username} удалены'
                                                           if server.delete_session(username=el.username)
                                                           else f'Ошибка удаления {el.username} сессий'
                                                           for el in (database.get_my_account(chat_id) or [])
                                                       ])))
           ], analyze=lambda x, chat_id, *args: None if len(x.get_keys(chat_id)) > 2 else Result(x.prev_button, 'У вас нет аккаунтов'))
])








