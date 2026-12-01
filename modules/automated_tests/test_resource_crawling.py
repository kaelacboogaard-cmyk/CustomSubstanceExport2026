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

"""Test resources crawling"""

import unittest

import substance_painter.event
import substance_painter.resource

from . import resources


class TestRessourceCrawling(unittest.TestCase):
    """Test ressources crawling"""

    @staticmethod
    def _wait_end_of_crawling(shelves, timeout):
        while True:
            shelves = list(filter(substance_painter.resource.Shelf.is_crawling, shelves))
            if not shelves:
                break
            resources.fiber_wait_for_event(substance_painter.event.ShelfCrawlingEnded, timeout)

    @staticmethod
    def _register_crawling_events_listener(event_cls):
        shelf_names = list()

        def on_crawling_event(event):
            shelf_names.append(event.shelf_name)

        substance_painter.event.DISPATCHER.connect(event_cls, on_crawling_event)
        return (on_crawling_event, shelf_names)

    def test_refresh_shelf_triggers_crawling_event(self):
        """Refresh the shelf and check that a start crawling event is triggered."""

        timeout = 10.0  #seconds
        shelves = substance_painter.resource.Shelves.all()
        self._wait_end_of_crawling(shelves, timeout)

        _started_callback, started_shelf_names = self._register_crawling_events_listener(
            substance_painter.event.ShelfCrawlingStarted)

        _ended_callback, ended_shelf_names = self._register_crawling_events_listener(
            substance_painter.event.ShelfCrawlingEnded)

        shelf_names = sorted(map(substance_painter.resource.Shelf.name, shelves))

        # launch of crawling
        substance_painter.resource.Shelves.refresh_all()
        self.assertTrue(all(map(substance_painter.resource.Shelf.is_crawling, shelves)))
        self.assertEqual(shelf_names, sorted(started_shelf_names))
        self.assertEqual([], ended_shelf_names)
        # end of crawling
        self._wait_end_of_crawling(shelves, timeout)
        self.assertFalse(any(map(substance_painter.resource.Shelf.is_crawling, shelves)))
        self.assertEqual(shelf_names, sorted(started_shelf_names))
        self.assertEqual(shelf_names, sorted(ended_shelf_names))
