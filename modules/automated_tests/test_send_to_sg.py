##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2021 Adobe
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

"""Test send to Sg"""

import os.path
import unittest
import send_to_sg
import _substance_painter.feature
import _substance_painter.interop

from . import log_message, is_tag_disabled


@unittest.skipUnless(
    _substance_painter.feature.is_enabled(_substance_painter.feature.RunTimeFeature.AdobeInterop)
    and not is_tag_disabled('ADOBE_INTEROP'), "Requires Adobe Interop feature.")
class TestSendToSgAvailable(unittest.TestCase):
    """Check preconditions for the plugin to work"""

    def test_plugin_not_overriden(self):
        """Check that the plugin is not overriden"""
        default_plugin_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        send_to_sg_plugin_dir = os.path.dirname(
            os.path.dirname(os.path.dirname(send_to_sg.__file__)))
        self.assertEqual(default_plugin_dir, send_to_sg_plugin_dir,
                         "The default plugin is overriden")

    def test_plugin_not_discarded(self):
        """Check that the plugin is not discarded"""
        self.assertFalse(send_to_sg.discard_plugin(), "The plugin is discarded")

    def test_feature_is_enabled(self):
        """Check that the feature is enabled"""
        self.assertTrue(
            _substance_painter.feature.is_enabled(
                _substance_painter.feature.RunTimeFeature.AdobeInterop), "The feature is disabled")

    def test_sg_is_found(self):
        """Check that Sg installation is found"""
        sg_app_code = _substance_painter.interop.AppCode.STAGER
        log_message("Sg install path:'{}'".format(
            _substance_painter.interop.get_app_launch_command(sg_app_code)))
        self.assertTrue(
            _substance_painter.interop.is_app_installed(sg_app_code),
            "Sg is not found.\nApp info debug log:\n{}".format(
                _substance_painter.interop.app_info_debug_log()))

    def test_aid(self):
        """Check that AID initialisation is successful"""
        self.assertIn('AID_STATUS_SUCCESS', _substance_painter.interop.app_info_debug_log(),
                      "AID initialisation failed")

    def test_vulcan_message(self):
        """Check that vulcan message initialisation is successful"""
        self.assertIn('VulcanMessageErrorCode_Success',
                      _substance_painter.interop.MessageDispatcher().debug_log(),
                      "Vulcan Message initialisation failed")
