# Copyright 2017-2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

from xivo_dao.resources.moh import dao as moh_dao
from xivo_dao.resources.user import dao as user_dao

from wazo_confd.helpers.destination import GetMohFromActionArg2Resource
from wazo_confd.helpers.validator import GetResource, ValidationGroup, Validator


# This is a copy of the Destination validator with the difference that not all resources are
# validated and the fields are not the same as the dialaction table
class ClosedDestinationValidator:
    _VALIDATORS = {
        'user': [
            GetResource('fallback_actionid', user_dao.get, 'User'),
            GetMohFromActionArg2Resource(moh_dao.get),
        ],
    }

    def validate(self, schedule):
        for validator in self._VALIDATORS.get(schedule.fallback_action, []):
            validator.validate(schedule)


class ScheduleModelValidator(Validator):
    def __init__(self, destination_validator):
        self._destination_validator = destination_validator

    def validate(self, schedule):
        self._destination_validator.validate(schedule.closed_destination)


def build_validator():
    schedule_validator = ScheduleModelValidator(ClosedDestinationValidator())
    return ValidationGroup(create=[schedule_validator], edit=[schedule_validator])
