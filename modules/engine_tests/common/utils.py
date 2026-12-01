import substance_painter as sp
from enum import Enum


class Asm:
    # old channeltype definition until 5552dd1413718fa985badc81b1247c77bab1a1fb
    class ChannelType(Enum):
        BaseColor                   = sp.textureset.ChannelType.BaseColor.value
        BaseWeight                  = sp.textureset.ChannelType.BaseWeight.value
        BaseDiffuseRoughness        = sp.textureset.ChannelType.BaseDiffuseRoughness.value
        Height                      = sp.textureset.ChannelType.Height.value
        Specular                    = sp.textureset.ChannelType.Specular.value
        SpecularEdgeColor           = sp.textureset.ChannelType.SpecularEdgeColor.value
        Opacity                     = sp.textureset.ChannelType.Opacity.value
        Emissive                    = sp.textureset.ChannelType.Emissive.value
        Displacement                = sp.textureset.ChannelType.Displacement.value
        Glossiness                  = sp.textureset.ChannelType.Glossiness.value
        Roughness                   = sp.textureset.ChannelType.Roughness.value
        Anisotropylevel             = sp.textureset.ChannelType.Anisotropylevel.value
        SpecularRoughnessAnisotropy = sp.textureset.ChannelType.Anisotropylevel.value
        Anisotropyangle             = sp.textureset.ChannelType.Anisotropyangle.value
        Tangent                     = sp.textureset.ChannelType.Tangent.value
        Transmissive                = sp.textureset.ChannelType.Transmissive.value
        TransmissionWeight          = sp.textureset.ChannelType.TransmissionWeight.value
        Reflection                  = sp.textureset.ChannelType.Reflection.value
        Ior                         = sp.textureset.ChannelType.Ior.value
        Metallic                    = sp.textureset.ChannelType.Metallic.value
        SpecularWeight              = sp.textureset.ChannelType.SpecularWeight.value
        Normal                      = sp.textureset.ChannelType.Normal.value
        AO                          = sp.textureset.ChannelType.AO.value
        Diffuse                     = sp.textureset.ChannelType.Diffuse.value
        Specularlevel               = sp.textureset.ChannelType.Specularlevel.value
        BlendingMask                = sp.textureset.ChannelType.BlendingMask.value
        Translucency                = sp.textureset.ChannelType.Translucency.value
        AbsorptionColor             = sp.textureset.ChannelType.AbsorptionColor.value
        Scattering                  = sp.textureset.ChannelType.Scattering.value
        ScatteringColor             = sp.textureset.ChannelType.ScatteringColor.value
        SheenOpacity                = sp.textureset.ChannelType.SheenOpacity.value
        SheenRoughness              = sp.textureset.ChannelType.SheenRoughness.value
        SheenColor                  = sp.textureset.ChannelType.SheenColor.value
        CoatOpacity                 = sp.textureset.ChannelType.CoatOpacity.value
        CoatColor                   = sp.textureset.ChannelType.CoatColor.value
        CoatRoughness               = sp.textureset.ChannelType.CoatRoughness.value
        CoatSpecularLevel           = sp.textureset.ChannelType.CoatSpecularLevel.value
        CoatNormal                  = sp.textureset.ChannelType.CoatNormal.value
        CoatRoughnessAnisotropy     = sp.textureset.ChannelType.CoatRoughnessAnisotropy.value
        ThinFilmWeight              = sp.textureset.ChannelType.ThinFilmWeight.value
        User0                       = sp.textureset.ChannelType.User0.value
        User1                       = sp.textureset.ChannelType.User1.value
        User2                       = sp.textureset.ChannelType.User2.value
        User3                       = sp.textureset.ChannelType.User3.value
        User4                       = sp.textureset.ChannelType.User4.value
        User5                       = sp.textureset.ChannelType.User5.value
        User6                       = sp.textureset.ChannelType.User6.value
        User7                       = sp.textureset.ChannelType.User7.value
        User8                       = sp.textureset.ChannelType.User8.value
        User9                       = sp.textureset.ChannelType.User9.value
        User10                      = sp.textureset.ChannelType.User10.value
        User11                      = sp.textureset.ChannelType.User11.value
        User12                      = sp.textureset.ChannelType.User12.value
        User13                      = sp.textureset.ChannelType.User13.value
        User14                      = sp.textureset.ChannelType.User14.value
        User15                      = sp.textureset.ChannelType.User15.value
        User16                      = sp.textureset.ChannelType.User16.value
        User17                      = sp.textureset.ChannelType.User17.value
        User18                      = sp.textureset.ChannelType.User18.value
        User19                      = sp.textureset.ChannelType.User19.value

