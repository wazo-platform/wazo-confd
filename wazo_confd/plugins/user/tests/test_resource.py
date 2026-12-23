# Copyright 2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

import unittest
from unittest.mock import Mock, patch

from flask import Flask
from hamcrest import assert_that, equal_to

from ..resource import UserList


class TestUserList(unittest.TestCase):
    def setUp(self):
        self.service = Mock()
        self.service.search_collated.return_value = Mock(total=1, items=['user'])
        self.schema = Mock()
        self.summary_schema = Mock()
        self.resource = UserList(
            self.service, Mock(), self.schema, {'summary': self.summary_schema}
        )
        patcher = patch.object(UserList, '_build_tenant_list', return_value=None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def get(self, query_string):
        with Flask(__name__).test_request_context(query_string=query_string):
            return self.resource.get()

    def test_get_dumps_with_the_given_schema(self):
        result = self.get({})

        assert_that(
            result, equal_to({'total': 1, 'items': self.schema.dump.return_value})
        )
        self.schema.dump.assert_called_once_with(['user'], many=True)

    def test_get_dumps_with_the_given_schema_of_the_view(self):
        result = self.get({'view': 'summary'})

        assert_that(result['items'], equal_to(self.summary_schema.dump.return_value))
        self.schema.dump.assert_not_called()
