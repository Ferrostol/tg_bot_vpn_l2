from sqlalchemy.orm import Session, aliased
from sqlalchemy import or_
import models


# Создаем таблицы для проекта
def create_all_tables():
    models.create_db()


# Информация по серверам из таблицы servers
@models.with_session
def add_server(name, domain, ip, main = False, session: Session = Session()) -> models.Server:
    new_server = models.Server(name=name, domain=domain, ip=ip, main=main)
    session.add(new_server)
    session.flush()
    session.commit()
    session.refresh(new_server)
    return new_server

@models.with_session
def delete_server(server: models.Server, session: Session = Session()):
    session.delete(server)


@models.with_session
def get_count_servers(session: Session = Session()) -> int:
    servers_count = (
        session.query(models.Server)
        .count()
    )
    return servers_count


@models.with_session
def get_all_servers(enabled=None, session: Session = Session()) -> list[models.Server]:
    servers = (
        session.query(models.Server)
        .all()
    )
    return servers


# Работа с пользователями из таблицы vpn_users
@models.with_session
def add_vpn_user(username: str,
                 password: str,
                 server: models.Server,
                 combine: bool = False,
                 session: Session = Session()
) -> models.VpnUser:
    new_vpn_user = models.VpnUser(username=username, password=password, server=server, combine=combine)
    session.add(new_vpn_user)
    session.flush()
    session.commit()
    session.refresh(new_vpn_user)
    return new_vpn_user

@models.with_session
def delete_vpn_user(user: models.VpnUser, session: Session = Session()):
    session.delete(user)
    session.flush()
    session.commit()

@models.with_session
def get_count_vpn_users(session: Session = Session()) -> int:
    vpn_users_count = (
        session.query(models.VpnUser)
        .count()
    )
    return vpn_users_count


@models.with_session
def enable_user_vpn(user: models.VpnUser, enabled: bool | None, session: Session = Session()) -> models.VpnUser:
    user.status = enabled
    session.add(user)
    session.flush()
    session.commit()
    session.refresh(user)
    return user

@models.with_session
def get_all_vpn_users(server: models.Server | None = None,
                      enabled: bool | None = None,
                      session: Session = Session()
) -> list[models.VpnUser]:
    vpn_users = (
        session.query(models.VpnUser)
        .filter(or_(models.VpnUser.server == server, server is None))
        .filter(or_(models.VpnUser.status == enabled, enabled is None))
        .all()
    )
    return vpn_users


# Работа с пользователями TG из таблицы tg_users
@models.with_session
def get_tg_user_by_id(user_id: int, session: Session = Session()) -> models.TgUser | None:
    tg_user = (
        session.query(models.TgUser)
        .filter_by(telegram_user_id=user_id)
        .first()
    )
    return tg_user

@models.with_session
def add_tg_user(telegram_user_id: str,
                username: str = 'Нет имени пользователя',
                role: models.Role = models.Role.user,
                enabled: bool | None = False,
                session: Session = Session()
) -> models.TgUser:
    new_tg_user = models.TgUser(telegram_user_id=telegram_user_id, username=username, enabled=enabled, role=role)
    session.add(new_tg_user)
    session.flush()
    session.commit()
    session.refresh(new_tg_user)
    return new_tg_user

@models.with_session
def delete_tg_user(user:models.TgUser, session: Session = Session()):
    session.delete(user)
    session.flush()
    session.commit()

@models.with_session
def get_all_tg_username(username: str|None=None,
                        enabled: bool|None=None,
                        session: Session = Session()
) -> list[models.TgUser]:
    tg_usernames = (
        session.query(models.TgUser)
        .filter(or_(models.TgUser.enabled == enabled,  enabled is None))
        .filter(or_(models.TgUser.username == username, username is None))
        .all()
    )
    return tg_usernames

@models.with_session
def get_count_tg_users(session: Session = Session()) -> int:
    users_count = (
        session.query(models.TgUser)
        .count()
    )
    return users_count


@models.with_session
def get_enable_user(tg_user_id: str, session: Session = Session()) -> bool | None:
    enable_user = (
        session.query(models.TgUser)
        .filter_by(telegram_user_id=tg_user_id)
        .first()
    )
    return enable_user.enabled if enable_user else None


def get_role_user(tg_user_id: int) -> str | None:
    tg_user = get_tg_user_by_id(user_id=tg_user_id)
    return tg_user.role if tg_user else None

@models.with_session
def enable_user_tg(tg_user: models.TgUser, enabled: bool, session: Session = Session()) -> models.TgUser:
    tg_user.enabled = enabled
    session.add(tg_user)
    session.flush()
    session.commit()
    session.refresh(tg_user)
    return tg_user


@models.with_session# Работа с таблицей связи пользователя TG с его аккаунтами tg_vpn_relations
def get_my_account(tg_user_id: int, session: Session = Session()) -> list[models.VpnUser]:
    tg_user = (
        session.query(models.TgUser)
        .filter_by(telegram_user_id=tg_user_id)
        .first()
    )
    if tg_user is None:
        return []
    accounts = [rels.vpn_user for rels in tg_user.tg_vpn_rels]
    return accounts

@models.with_session
def connect_tg_vpn(tg_user_id: int,
                   vpn_user: models.VpnUser,
                   session: Session = Session()
) -> models.TgVpnRelation | None:
    tg_user = get_tg_user_by_id(user_id=tg_user_id)
    if tg_user is None:
        return None
    new_connect = models.TgVpnRelation(tg_usr=tg_user.id, vpn_usr=vpn_user.id)
    session.add(new_connect)
    session.flush()
    session.commit()
    session.refresh(new_connect)
    return new_connect

@models.with_session
def unconnect_user(rel: models.TgVpnRelation, session: Session = Session()):
    session.delete(rel)
    session.flush()
    session.commit()
