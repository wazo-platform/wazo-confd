# Copyright 2016-2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

from .resource import IvrItem, IvrList
from .schema import IvrSchema
from .service import build_service


class Plugin:
    def load(self, dependencies):
        api = dependencies['api']
        service = build_service()

        schema = IvrSchema()

        api.add_resource(IvrList, '/ivr', resource_class_args=(service, schema))

        api.add_resource(
            IvrItem,
            '/ivr/<int:id>',
            endpoint='ivr',
            resource_class_args=(service, schema),
        )
