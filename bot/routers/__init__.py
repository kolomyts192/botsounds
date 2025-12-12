from aiogram import Router

from .main.handlers import router as main_router
from .help.handlers import router as help_router
from .devices.handlers import router as devices_router
from .drum_patterns.handlers import router as drum_patterns_router
from .subscribe.handlers import router as subscribe_router
from .unknown.handlers import router as unknown_router



routers: list[Router] = [
    main_router,
    help_router,
    devices_router,
    drum_patterns_router,
    subscribe_router,
    unknown_router
]

__all__ = ['routers']