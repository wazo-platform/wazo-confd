# Copyright 2025-2026 The Wazo Authors  (see the AUTHORS file)
# SPDX-License-Identifier: GPL-3.0-or-later

from xivo.mallow import fields

from wazo_confd.helpers.mallow import AsteriskLine, BaseSchema


class RecordingAnnouncementSchema(BaseSchema):
    recording_start = fields.String(
        validate=AsteriskLine(),
        attribute='record_start_announcement',
        allow_none=True,
        dump_default=None,
    )
    recording_stop = fields.String(
        validate=AsteriskLine(),
        attribute='record_stop_announcement',
        allow_none=True,
        dump_default=None,
    )
