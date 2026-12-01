##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2026 Adobe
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

"""Test Ssl import"""
import unittest


class TestSslImport(unittest.TestCase):
    """Test ssl import"""

    def test_import_ssl(self):
        """Test that ssl module can be imported"""
        try:
            import ssl  # pylint: disable=import-outside-toplevel, unused-import
        except:  # pylint: disable=bare-except
            self.fail("Failed to import ssl module.")
