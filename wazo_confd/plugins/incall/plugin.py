# Copyright 2016-2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

from .middleware import IncallMiddleWare
from .resource import IncallItem, IncallList
from .schema import IncallSchema
from .service import build_service


class Plugin:
    def load(self, dependencies):
        api = dependencies['api']
        middleware_handle = dependencies['middleware_handle']
        service = build_service()
        incall_middleware = IncallMiddleWare(service)
        middleware_handle.register('incall', incall_middleware)
        schema = IncallSchema()

        api.add_resource(
            IncallList,
            '/incalls',
            resource_class_args=(
                service,
                incall_middleware,
                schema,
            ),
        )

        api.add_resource(
            IncallItem,
            '/incalls/<int:id>',
            endpoint='incalls',
            resource_class_args=(
                service,
                incall_middleware,
                schema,
            ),
        )
