# Copyright 2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

import importlib
import pkgutil

import wazo_confd.plugins


def import_all_schemas() -> None:
    # Schemas refer to each other by name: the marshmallow registry must know all of them
    for module in pkgutil.walk_packages(
        wazo_confd.plugins.__path__, 'wazo_confd.plugins.'
    ):
        if module.name.endswith(('.schema', '.resource')):
            importlib.import_module(module.name)
