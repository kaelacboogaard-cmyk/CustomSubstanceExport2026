##########################################################################
# ADOBE CONFIDENTIAL
#
# Copyright 2023 Adobe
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

from substance_painter import layerstack
from substance_painter.colormanagement import GenericColorSpace


class ComparisonUtils:

    def assertIterableFloatEqual(self, lhs, rhs, places=7, msg=None, delta=None):
        for x, y in zip(lhs, rhs):
            self.assertAlmostEqual(x, y, places, msg, delta)

    def assertColor4Equal(self, lhs, rhs, places=7, msg=None, delta=None):
        self.assertIterableFloatEqual(lhs[0].value, rhs[0].value, places, msg, delta)
        self.assertAlmostEqual(lhs[1], rhs[1])

    def assertColor3Equal(self, lhs, rhs, places=7, msg=None, delta=None):
        self.assertIterableFloatEqual(lhs.value, rhs.value, places, msg, delta)


def clean_stack(stack):
    for layer in layerstack.get_root_layer_nodes(stack):
        layerstack.delete_node(layer)
