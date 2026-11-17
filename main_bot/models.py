import enum

from sqlalchemy.orm import DeclarativeBase, relationship, sessionmaker
from sqlalchemy import create_engine, Column, Integer, String, Boolean, ForeignKey, Enum
from functools import wraps

import config


engine = create_engine(f'sqlite:///{config.database_file}',
    connect_args={"check_same_thread": False})
from sqlalchemy import event

@event.listens_for(engine, "connect")
def enable_foreign_keys(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()
Session = sessionmaker(bind=engine)


class Base(DeclarativeBase): pass

class Role(enum.Enum):
    admin = 'admin'
    user = 'user'

class Server(Base):
    __tablename__ = 'servers'
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    domain = Column(String, nullable=True)
    ip = Column(String, nullable=True)
    main = Column(Boolean, nullable=False, default=False)

    vpn_users = relationship('VpnUser', back_populates='server',
        cascade='all, delete', passive_deletes=True)


class VpnUser(Base):
    __tablename__ = 'vpn_users'
    id = Column(Integer, primary_key=True)
    username = Column(String, nullable=False)
    password = Column(String, nullable=False)
    status = Column(Boolean, nullable=False, default=True)
    server_id = Column(Integer, ForeignKey('servers.id', ondelete='CASCADE'))
    combine = Column(Boolean, nullable=False, default=False)

    server = relationship('Server', back_populates='vpn_users', passive_deletes=True)
    tg_vpn_rels = relationship('TgVpnRelation', back_populates='vpn_user',
        cascade='all, delete', passive_deletes=True)


class TgUser(Base):
    __tablename__ = 'tg_users'
    id = Column(Integer, primary_key=True)
    telegram_user_id = Column(String, nullable=False)
    username = Column(String, nullable=False)
    enabled = Column(Boolean, nullable=False, default=True)
    role = Column(Enum(Role), nullable=False)

    tg_vpn_rels = relationship('TgVpnRelation', back_populates='tg_user',
        cascade='all, delete', passive_deletes=True)


class TgVpnRelation(Base):
    __tablename__ = 'tg_vpn_relations'
    id = Column(Integer, primary_key=True)
    tg_usr = Column(Integer, ForeignKey('tg_users.id', ondelete='CASCADE'))
    vpn_usr = Column(Integer, ForeignKey('vpn_users.id', ondelete='CASCADE'))

    vpn_user = relationship('VpnUser', back_populates='tg_vpn_rels', passive_deletes=True)
    tg_user = relationship('TgUser', back_populates='tg_vpn_rels', passive_deletes=True)


def create_db():
    Base.metadata.create_all(engine)

def with_session(func):
    """
    Декоратор для автоматического управления сессией SQLAlchemy.
    Работает и для чтения, и для записи.
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        session = Session()
        try:
            result = func(*args, session=session, **kwargs)
            # Если во время выполнения функции были добавления — коммитим
            if session.new or session.dirty or session.deleted:
                session.commit()
            return result
        except Exception as e:
            session.rollback()
            return e
        finally:
            session.close()
    return wrapper