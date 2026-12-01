##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2020 Adobe
# All Rights Reserved.
#
# NOTICE:  All information contained herein is, and remains
# the property of Adobe and its suppliers, if any. The intellectual
# and technical concepts contained herein are proprietary to Adobe
# and its suppliers and are protected by all applicable intellectual
# property laws, including trade secret and copyright laws.
# Dissemination of this information or reproduction of this material
# is strictly forbidden unless prior written permission is obtained
# from Adobe.
##########################################################################

"""Test project events."""

import unittest

import substance_painter.event

from . import resources


class TestProjectEvents(unittest.TestCase):
    """Test that project events are triggered."""

    def test_create_and_close_project(self):
        """Test project create/close events"""

        event_received = list()

        def on_event(event):
            event_received.append(event)

        substance_painter.event.DISPATCHER.connect(substance_painter.event.ProjectCreated, on_event)
        substance_painter.event.DISPATCHER.connect(substance_painter.event.ProjectEditionEntered,
                                                   on_event)
        substance_painter.event.DISPATCHER.connect(substance_painter.event.ProjectEditionLeft,
                                                   on_event)
        substance_painter.event.DISPATCHER.connect(substance_painter.event.ProjectAboutToClose,
                                                   on_event)

        with resources.new_default_project():
            self.assertIsInstance(event_received[0], substance_painter.event.ProjectCreated)
            self.assertIsInstance(event_received[1], substance_painter.event.ProjectEditionEntered)

        self.assertIsInstance(event_received[2], substance_painter.event.ProjectEditionLeft)
        self.assertIsInstance(event_received[3], substance_painter.event.ProjectAboutToClose)
        self.assertEqual(len(event_received), 4)
