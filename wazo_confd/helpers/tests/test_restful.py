# Copyright 2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

import unittest
from unittest.mock import Mock

from flask import Flask
from hamcrest import assert_that, equal_to
from marshmallow.fields import Field

from ..restful import ListResource


class TestListResource(unittest.TestCase):
    def test_search_params_creates_no_field(self):
        with Flask(__name__).test_request_context('/?limit=1&search=a'):
            ListResource(Mock()).search_params()

            before = Field._creation_index
            params = ListResource(Mock()).search_params()

        assert_that(params, equal_to({'limit': 1, 'search': 'a'}))
        assert_that(Field._creation_index - before, equal_to(0))
