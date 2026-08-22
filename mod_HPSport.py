# -*- coding: utf-8 -*-
# KRYSYS.HP.Sport - tournament HP display (single mod)
# v2.0.0: OPAQUE top bars via native frag correlation bar's Flash HP bars.
#   BigWorld GUI.Window renders at ~50% transparency (unfixable engine limit).
#   The native frag-correlation-bar already has allyTeamHealthBar /
#   enemyTeamHealthBar as OPAQUE Flash display objects. Instead of hiding them
#   (v1.x did visible=false+GUI.Window plates), v2.0.0 SHOWS the native Flash
#   bars and restyles them (thicker, recolored, repositioned) via Flash display
#   object properties. HP sums are GUI.Text (opaque, confirmed all versions).
#   This eliminates all transparency from the top bar.
#   - ears: HP plates attached to native players panel rows (playersHealth.swf,
#           recolored to tournament blue/red at build time)
#   - top:  native frag bar Flash HP bars (opaque) restyled + GUI.Text sums
#           (opaque). WGL panel (TeamHealth.swf) still available via team.enable.
# Author: KRYSYS

__version__ = '1.0.0'

import os
import sys
import json
import codecs
import logging
import traceback

import BigWorld
import GUI
import ResMgr
import constants
from Event import Event, SafeEvent
from Vehicle import Vehicle
from helpers import dependency
from frameworks.wulf import WindowLayer
from gui.battle_control import avatar_getter
from gui.shared import g_eventBus
from gui.shared import EVENT_BUS_SCOPE
from gui.shared.events import GameEvent
from gui.shared.personality import ServicesLocator
from gui.app_loader.settings import APP_NAME_SPACE
from skeletons.gui.app_loader import GuiGlobalSpaceID
from skeletons.gui.battle_session import IBattleSessionProvider
from gui.Scaleform.framework.entities.View import View
from gui.Scaleform.framework.entities.BaseDAAPIComponent import BaseDAAPIComponent
from gui.Scaleform.framework.entities.DisposableEntity import EntityState
from gui.Scaleform.framework.managers.loaders import SFViewLoadParams
from gui.Scaleform.framework import g_entitiesFactories, ViewSettings, ScopeTemplates

try:
    from gui.modsSettingsApi import g_modsSettingsApi, templates as msa_templates
    _hasMSA = True
except ImportError:
    _hasMSA = False

MOD_NAME = 'KRYSYS.HPSport'
MSA_LINKAGE = 'KRYSYS_HPSport'
MSA_SETTINGS_VERSION = 18
logger = logging.getLogger(MOD_NAME)
CONFIG_PATH = os.path.join(os.getcwd(), 'mods', 'configs', 'KRYSYS.HPSport', 'config.json')
WHITE_DDS_B64 = 'RERTIHwAAAAPEAAABAAAAAQAAAAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACAAAABBAAAAAAAAACAAAAAAAP8AAP8AAP8AAAAAAAD/ABAAAAAAAAAAAAAAAAAAAAAAAAD/////////////////////////////////////////////////////////////////////////////////////'

RECOLOR_PY_B64 = 'IyAtKi0gY29kaW5nOiB1dGYtOCAtKi0KIyBLUllTWVMuSFAuU3BvcnQ6IHJlY29sb3IgcGxheWVyc0hlYWx0aC5zd2YgdG8gdG91cm5hbWVudCBwYWxldHRlLgojIFB5dGhvbiAyLjcgLyAzLnggY29tcGF0aWJsZSwgc3RkbGliIG9ubHkgKG5vIFBJTCkuCiMKIyBXaGF0IGl0IGRvZXMgKHBhcnNpbmcsIG5vIGJsaW5kIGJ5dGUgcGF0Y2hpbmcpOgojICAgMS4gImRlZmF1bHQiIHNraW46IHNvbGlkIERlZmluZVNoYXBlIGZpbGxzCiMgICAgICAgIGFsbHkgIGdyZWVuICM2Njk5MDAgLT4gVE9VUk5fQUxMWQojICAgICAgICBlbmVteSByZWQgICAjOUEwMjAxIC0+IFRPVVJOX0VORU1ZCiMgICAyLiAic2hpbmUiIHNraW46IERlZmluZUJpdHNMb3NzbGVzczIgQVJHQiBiaXRtYXBzLCBodWUtcm90YXRlZAojICAgICAgICBncmVlbiBiaXRtYXAgLT4gYmx1ZSAoVE9VUk5fQUxMWSBodWUpLCByZWQgYml0bWFwIC0+IFRPVVJOX0VORU1ZIGh1ZQojICAgICAgKGNvbG9yYmxpbmQgcHVycGxlIGFzc2V0cyBhcmUgbGVmdCB1bnRvdWNoZWQpCiMKIyBVc2FnZTogcHl0aG9uIHJlY29sb3JfcGxheWVyc0hlYWx0aC5weSA8aW4uc3dmPiA8b3V0LnN3Zj4KCmZyb20gX19mdXR1cmVfXyBpbXBvcnQgcHJpbnRfZnVuY3Rpb24KaW1wb3J0IGNvbG9yc3lzCmltcG9ydCBqc29uCmltcG9ydCBvcwppbXBvcnQgc3RydWN0CmltcG9ydCBzeXMKaW1wb3J0IHpsaWIKCiMgLS0tIHRvdXJuYW1lbnQgcGFsZXR0ZSAocmVhZCBmcm9tIGNvbmZpZy5qc29uIGlmIGF2YWlsYWJsZSkgLS0tLS0tLS0tLS0tLS0tCl9ERUZBVUxUX0FMTFkgPSAoNjgsIDExNCwgMTk2KSAgICAjICM0NDcyQzQgbXV0ZWQgYnJvYWRjYXN0IGJsdWUKX0RFRkFVTFRfRU5FTVkgPSAoMTg1LCA2NiwgNjYpICAgICMgI0I5NDI0MiBtdXRlZCBicm9hZGNhc3QgcmVkCgpkZWYgX3JlYWRfY29uZmlnX2NvbG9ycygpOgogICAgIiIiUmVhZCBiYXJDb2xvckFsbHkvYmFyQ29sb3JFbmVteSBmcm9tIGNvbmZpZy5qc29uLiIiIgogICAgX3RhbmtpID0gb3MuZW52aXJvbi5nZXQoJ1RBTktJX0RJUicsIHInRTpcR2FtZXNcVGFua2knKQogICAgcGF0aHMgPSBbCiAgICAgICAgb3MucGF0aC5qb2luKG9zLmdldGN3ZCgpLCAnbW9kcycsICdjb25maWdzJywgJ0tSWVNZUy5IUFNwb3J0JywgJ2NvbmZpZy5qc29uJyksCiAgICAgICAgb3MucGF0aC5qb2luKF90YW5raSwgJ21vZHMnLCAnY29uZmlncycsICdLUllTWVMuSFBTcG9ydCcsICdjb25maWcuanNvbicpLAogICAgICAgIG9zLnBhdGguam9pbihvcy5wYXRoLmRpcm5hbWUob3MucGF0aC5hYnNwYXRoKF9fZmlsZV9fKSksICcuLicsICcuLicsICcuLicsICdtb2RzJywgJ2NvbmZpZ3MnLCAnS1JZU1lTLkhQU3BvcnQnLCAnY29uZmlnLmpzb24nKSwKICAgIF0KICAgIGZvciBwIGluIHBhdGhzOgogICAgICAgIHRyeToKICAgICAgICAgICAgd2l0aCBvcGVuKHAsICdyJykgYXMgZjoKICAgICAgICAgICAgICAgIGNmZyA9IGpzb24ubG9hZChmKQogICAgICAgICAgICBuYiA9IGNmZy5nZXQoJ25hdGl2ZWJhcicsIHt9KQogICAgICAgICAgICBhbGx5ID0gdHVwbGUobmIuZ2V0KCdiYXJDb2xvckFsbHknLCBsaXN0KF9ERUZBVUxUX0FMTFkpKSlbOjNdCiAgICAgICAgICAgIGVuZW15ID0gdHVwbGUobmIuZ2V0KCdiYXJDb2xvckVuZW15JywgbGlzdChfREVGQVVMVF9FTkVNWSkpKVs6M10KICAgICAgICAgICAgcHJpbnQoJyAgcmVjb2xvcjogY29uZmlnIGNvbG9ycyBmcm9tICVzIC0+IGFsbHk9JXMgZW5lbXk9JXMnICUgKHAsIGFsbHksIGVuZW15KSkKICAgICAgICAgICAgcmV0dXJuIGFsbHksIGVuZW15CiAgICAgICAgZXhjZXB0IEV4Y2VwdGlvbjoKICAgICAgICAgICAgY29udGludWUKICAgIHByaW50KCcgIHJlY29sb3I6IG5vIGNvbmZpZyBmb3VuZCwgdXNpbmcgZGVmYXVsdHMgYWxseT0lcyBlbmVteT0lcycgJSAoX0RFRkFVTFRfQUxMWSwgX0RFRkFVTFRfRU5FTVkpKQogICAgcmV0dXJuIF9ERUZBVUxUX0FMTFksIF9ERUZBVUxUX0VORU1ZCgpUT1VSTl9BTExZLCBUT1VSTl9FTkVNWSA9IF9yZWFkX2NvbmZpZ19jb2xvcnMoKQoKIyBleGFjdCBzb3VyY2UgY29sb3JzIGJha2VkIGluIHRoZSBTV0YgKHZlcmlmaWVkIGJ5IHBhcnNpbmcgdjIwMjUtMDgtMjkpClNSQ19TT0xJRF9BTExZID0gKDEwMiwgMTUzLCAwKSAgICAgIyAjNjY5OTAwIGRlZmF1bHQtYWxseQpTUkNfU09MSURfRU5FTVkgPSAoMTU0LCAyLCAxKSAgICAgICMgIzlBMDIwMSBkZWZhdWx0LWVuZW15ClNSQ19TSElORV9BTExZID0gKDE0OSwgMTk4LCA2MCkgICAgIyBkb21pbmFudCBvZiBzaGluZS1hbGx5IGJpdG1hcApTUkNfU0hJTkVfRU5FTVkgPSAoMjI4LCA5MSwgNzMpICAgICMgZG9taW5hbnQgb2Ygc2hpbmUtZW5lbXkgYml0bWFwCgoKZGVmIF91OChkYXRhLCBwb3MpOgogICAgcmV0dXJuIHN0cnVjdC51bnBhY2tfZnJvbSgnQicsIGRhdGEsIHBvcylbMF0KCgpjbGFzcyBCaXRSZWFkZXIob2JqZWN0KToKICAgIGRlZiBfX2luaXRfXyhzZWxmLCBkYXRhLCBwb3M9MCk6CiAgICAgICAgc2VsZi5kYXRhID0gZGF0YQogICAgICAgIHNlbGYuYnl0ZSA9IHBvcwogICAgICAgIHNlbGYuYml0ID0gMAoKICAgIGRlZiByZWFkX3ViKHNlbGYsIG4pOgogICAgICAgIHYgPSAwCiAgICAgICAgZm9yIF8gaW4gcmFuZ2Uobik6CiAgICAgICAgICAgIHYgPSAodiA8PCAxKSB8ICgoX3U4KHNlbGYuZGF0YSwgc2VsZi5ieXRlKSA+PiAoNyAtIHNlbGYuYml0KSkgJiAxKQogICAgICAgICAgICBzZWxmLmJpdCArPSAxCiAgICAgICAgICAgIGlmIHNlbGYuYml0ID09IDg6CiAgICAgICAgICAgICAgICBzZWxmLmJpdCA9IDAKICAgICAgICAgICAgICAgIHNlbGYuYnl0ZSArPSAxCiAgICAgICAgcmV0dXJuIHYKCiAgICBkZWYgcmVhZF9zYihzZWxmLCBuKToKICAgICAgICB2ID0gc2VsZi5yZWFkX3ViKG4pCiAgICAgICAgaWYgdiAmICgxIDw8IChuIC0gMSkpOgogICAgICAgICAgICB2IC09ICgxIDw8IG4pCiAgICAgICAgcmV0dXJuIHYKCiAgICBkZWYgYWxpZ24oc2VsZik6CiAgICAgICAgaWYgc2VsZi5iaXQ6CiAgICAgICAgICAgIHNlbGYuYml0ID0gMAogICAgICAgICAgICBzZWxmLmJ5dGUgKz0gMQoKCmRlZiBza2lwX3JlY3QoZGF0YSwgcG9zKToKICAgIGJyID0gQml0UmVhZGVyKGRhdGEsIHBvcykKICAgIG5iaXRzID0gYnIucmVhZF91Yig1KQogICAgZm9yIF8gaW4gcmFuZ2UoNCk6CiAgICAgICAgYnIucmVhZF9zYihuYml0cykKICAgIGJyLmFsaWduKCkKICAgIHJldHVybiBici5ieXRlCgoKZGVmIHNraXBfbWF0cml4KGRhdGEsIHBvcyk6CiAgICBiciA9IEJpdFJlYWRlcihkYXRhLCBwb3MpCiAgICBpZiBici5yZWFkX3ViKDEpOgogICAgICAgIG5iID0gYnIucmVhZF91Yig1KQogICAgICAgIGJyLnJlYWRfc2IobmIpCiAgICAgICAgYnIucmVhZF9zYihuYikKICAgIGlmIGJyLnJlYWRfdWIoMSk6CiAgICAgICAgbmIgPSBici5yZWFkX3ViKDUpCiAgICAgICAgYnIucmVhZF9zYihuYikKICAgICAgICBici5yZWFkX3NiKG5iKQogICAgbmIgPSBici5yZWFkX3ViKDUpCiAgICBici5yZWFkX3NiKG5iKQogICAgYnIucmVhZF9zYihuYikKICAgIGJyLmFsaWduKCkKICAgIHJldHVybiBici5ieXRlCgoKZGVmIGl0ZXJfdGFncyhib2R5LCBwb3MpOgogICAgIiIiWWllbGQgKGNvZGUsIHRhZ19wb3MsIGRhdGFfcG9zLCBkYXRhX2xlbikuIFN0b3BzIGF0IEVuZCB0YWcuIiIiCiAgICB3aGlsZSBwb3MgPCBsZW4oYm9keSk6CiAgICAgICAgY29kZV9sZW4gPSBzdHJ1Y3QudW5wYWNrX2Zyb20oJzxIJywgYm9keSwgcG9zKVswXQogICAgICAgIGNvZGUgPSBjb2RlX2xlbiA+PiA2CiAgICAgICAgbGVuZ3RoID0gY29kZV9sZW4gJiAweDNGCiAgICAgICAgaGVhZGVyID0gMgogICAgICAgIGlmIGxlbmd0aCA9PSAweDNGOgogICAgICAgICAgICBsZW5ndGggPSBzdHJ1Y3QudW5wYWNrX2Zyb20oJzxJJywgYm9keSwgcG9zICsgMilbMF0KICAgICAgICAgICAgaGVhZGVyID0gNgogICAgICAgIHlpZWxkIGNvZGUsIHBvcywgcG9zICsgaGVhZGVyLCBsZW5ndGgKICAgICAgICBwb3MgKz0gaGVhZGVyICsgbGVuZ3RoCiAgICAgICAgaWYgY29kZSA9PSAwOgogICAgICAgICAgICBicmVhawoKCmRlZiBzb2xpZF9maWxsX29mZnNldHMoYm9keSwgZGF0YV9wb3MsIHNoYXBlX3Zlcik6CiAgICAiIiJSZXR1cm4gWyhhYnNfb2Zmc2V0X29mX3JnYiwgKHIsZyxiKSldIGZvciBzb2xpZCBmaWxscyBvZiBhIERlZmluZVNoYXBlIHRhZy4iIiIKICAgIHBvcyA9IGRhdGFfcG9zICsgMiAgICAgICAgICAgICAgICAgICAgICMgc2hhcGUgaWQKICAgIHBvcyA9IHNraXBfcmVjdChib2R5LCBwb3MpICAgICAgICAgICAgICMgc2hhcGUgYm91bmRzCiAgICBpZiBzaGFwZV92ZXIgPT0gNDoKICAgICAgICBwb3MgPSBza2lwX3JlY3QoYm9keSwgcG9zKQogICAgICAgIHBvcyArPSAxCiAgICBvdXQgPSBbXQogICAgY291bnQgPSBfdTgoYm9keSwgcG9zKQogICAgcG9zICs9IDEKICAgIGlmIGNvdW50ID09IDB4RkYgYW5kIHNoYXBlX3ZlciA+PSAyOgogICAgICAgIGNvdW50ID0gc3RydWN0LnVucGFja19mcm9tKCc8SCcsIGJvZHksIHBvcylbMF0KICAgICAgICBwb3MgKz0gMgogICAgZm9yIF8gaW4gcmFuZ2UoY291bnQpOgogICAgICAgIGZ0eXBlID0gX3U4KGJvZHksIHBvcykKICAgICAgICBwb3MgKz0gMQogICAgICAgIGlmIGZ0eXBlID09IDB4MDA6CiAgICAgICAgICAgIHJnYiA9IChfdTgoYm9keSwgcG9zKSwgX3U4KGJvZHksIHBvcyArIDEpLCBfdTgoYm9keSwgcG9zICsgMikpCiAgICAgICAgICAgIG91dC5hcHBlbmQoKHBvcywgcmdiKSkKICAgICAgICAgICAgcG9zICs9IDQgaWYgc2hhcGVfdmVyID49IDMgZWxzZSAzCiAgICAgICAgZWxpZiBmdHlwZSBpbiAoMHgxMCwgMHgxMiwgMHgxMyk6CiAgICAgICAgICAgIHBvcyA9IHNraXBfbWF0cml4KGJvZHksIHBvcykKICAgICAgICAgICAgbiA9IF91OChib2R5LCBwb3MpICYgMHgwRgogICAgICAgICAgICBwb3MgKz0gMQogICAgICAgICAgICBwb3MgKz0gbiAqICg0IGlmIHNoYXBlX3ZlciA+PSAzIGVsc2UgMykgKyBuICAjIHJhdGlvK2NvbG9yIHBlciByZWNvcmQKICAgICAgICAgICAgaWYgZnR5cGUgPT0gMHgxMzoKICAgICAgICAgICAgICAgIHBvcyArPSAxCiAgICAgICAgZWxpZiBmdHlwZSBpbiAoMHg0MCwgMHg0MSwgMHg0MiwgMHg0Myk6CiAgICAgICAgICAgIHBvcyArPSAyCiAgICAgICAgICAgIHBvcyA9IHNraXBfbWF0cml4KGJvZHksIHBvcykKICAgICAgICBlbHNlOgogICAgICAgICAgICByYWlzZSBWYWx1ZUVycm9yKCd1bmtub3duIGZpbGwgdHlwZSAweCUwMngnICUgZnR5cGUpCiAgICByZXR1cm4gb3V0CgoKZGVmIGh1ZV90cmFuc2Zvcm0ocGl4ZWxzLCBzcmNfcmdiLCBkc3RfcmdiKToKICAgICIiIlJvdGF0ZSBodWUgLyByZXNjYWxlIHNhdCt2YWwgb2YgcHJlbXVsdGlwbGllZCBBUkdCIHBpeGVsIGJ5dGVzIHNvIHRoYXQKICAgIHNyY19yZ2IgbWFwcyBvbnRvIGRzdF9yZ2I7IGtlZXBzIGludGVybmFsIGdyYWRpZW50cy4gUmV0dXJucyBuZXcgYnl0ZXMuIiIiCiAgICBzaCwgc3MsIHN2ID0gY29sb3JzeXMucmdiX3RvX2hzdihzcmNfcmdiWzBdIC8gMjU1LjAsIHNyY19yZ2JbMV0gLyAyNTUuMCwgc3JjX3JnYlsyXSAvIDI1NS4wKQogICAgZGgsIGRzLCBkdiA9IGNvbG9yc3lzLnJnYl90b19oc3YoZHN0X3JnYlswXSAvIDI1NS4wLCBkc3RfcmdiWzFdIC8gMjU1LjAsIGRzdF9yZ2JbMl0gLyAyNTUuMCkKICAgIGRodWUgPSBkaCAtIHNoCiAgICBzbXVsID0gKGRzIC8gc3MpIGlmIHNzID4gMWUtNiBlbHNlIDEuMAogICAgdm11bCA9IChkdiAvIHN2KSBpZiBzdiA+IDFlLTYgZWxzZSAxLjAKICAgIG91dCA9IGJ5dGVhcnJheShwaXhlbHMpCiAgICBjYWNoZSA9IHt9CiAgICBmb3IgaSBpbiByYW5nZSgwLCBsZW4ob3V0KSwgNCk6CiAgICAgICAgYSA9IG91dFtpXQogICAgICAgIHIsIGcsIGIgPSBvdXRbaSArIDFdLCBvdXRbaSArIDJdLCBvdXRbaSArIDNdCiAgICAgICAga2V5ID0gKGEsIHIsIGcsIGIpCiAgICAgICAgZ290ID0gY2FjaGUuZ2V0KGtleSkKICAgICAgICBpZiBnb3QgaXMgTm9uZToKICAgICAgICAgICAgaWYgYSA9PSAwOgogICAgICAgICAgICAgICAgZ290ID0gKHIsIGcsIGIpCiAgICAgICAgICAgIGVsc2U6CiAgICAgICAgICAgICAgICAjIHVuLXByZW11bHRpcGx5CiAgICAgICAgICAgICAgICB1ciA9IG1pbigyNTUsIHIgKiAyNTUgLy8gYSkKICAgICAgICAgICAgICAgIHVnID0gbWluKDI1NSwgZyAqIDI1NSAvLyBhKQogICAgICAgICAgICAgICAgdWIgPSBtaW4oMjU1LCBiICogMjU1IC8vIGEpCiAgICAgICAgICAgICAgICBoLCBzLCB2ID0gY29sb3JzeXMucmdiX3RvX2hzdih1ciAvIDI1NS4wLCB1ZyAvIDI1NS4wLCB1YiAvIDI1NS4wKQogICAgICAgICAgICAgICAgaCA9IChoICsgZGh1ZSkgJSAxLjAKICAgICAgICAgICAgICAgIHMgPSBtaW4oMS4wLCBtYXgoMC4wLCBzICogc211bCkpCiAgICAgICAgICAgICAgICB2ID0gbWluKDEuMCwgbWF4KDAuMCwgdiAqIHZtdWwpKQogICAgICAgICAgICAgICAgbnIsIG5nLCBuYiA9IGNvbG9yc3lzLmhzdl90b19yZ2IoaCwgcywgdikKICAgICAgICAgICAgICAgICMgcmUtcHJlbXVsdGlwbHkKICAgICAgICAgICAgICAgIGdvdCA9IChpbnQocm91bmQobnIgKiAyNTUpKSAqIGEgLy8gMjU1LAogICAgICAgICAgICAgICAgICAgICAgIGludChyb3VuZChuZyAqIDI1NSkpICogYSAvLyAyNTUsCiAgICAgICAgICAgICAgICAgICAgICAgaW50KHJvdW5kKG5iICogMjU1KSkgKiBhIC8vIDI1NSkKICAgICAgICAgICAgY2FjaGVba2V5XSA9IGdvdAogICAgICAgIG91dFtpICsgMV0sIG91dFtpICsgMl0sIG91dFtpICsgM10gPSBnb3QKICAgIHJldHVybiBieXRlcyhvdXQpCgoKZGVmIGNsYXNzaWZ5X2JpdG1hcChwaXhlbHMpOgogICAgIiIiJ2FsbHknIChncmVlbiksICdlbmVteScgKHJlZC9vcmFuZ2UpIG9yIE5vbmUsIGJ5IGF2ZXJhZ2UgaHVlIG9mIG9wYXF1ZSBwaXhlbHMuIiIiCiAgICB0ciA9IHRnID0gdGIgPSBuID0gMAogICAgZm9yIGkgaW4gcmFuZ2UoMCwgbGVuKHBpeGVscyksIDQpOgogICAgICAgIGEgPSBwaXhlbHNbaV0gaWYgaXNpbnN0YW5jZShwaXhlbHNbaV0sIGludCkgZWxzZSBvcmQocGl4ZWxzW2ldKQogICAgICAgIGlmIGEgPCAyMDA6CiAgICAgICAgICAgIGNvbnRpbnVlCiAgICAgICAgcHggPSBwaXhlbHNbaSArIDE6aSArIDRdCiAgICAgICAgciwgZywgYiA9IChweFswXSwgcHhbMV0sIHB4WzJdKSBpZiBpc2luc3RhbmNlKHB4WzBdLCBpbnQpIGVsc2UgKG9yZChweFswXSksIG9yZChweFsxXSksIG9yZChweFsyXSkpCiAgICAgICAgdHIgKz0gcgogICAgICAgIHRnICs9IGcKICAgICAgICB0YiArPSBiCiAgICAgICAgbiArPSAxCiAgICBpZiBub3QgbjoKICAgICAgICByZXR1cm4gTm9uZQogICAgciwgZywgYiA9IHRyIC8gZmxvYXQobikgLyAyNTUsIHRnIC8gZmxvYXQobikgLyAyNTUsIHRiIC8gZmxvYXQobikgLyAyNTUKICAgIGgsIHMsIHYgPSBjb2xvcnN5cy5yZ2JfdG9faHN2KHIsIGcsIGIpCiAgICBkZWcgPSBoICogMzYwLjAKICAgIGlmIHMgPCAwLjI1OgogICAgICAgIHJldHVybiBOb25lCiAgICBpZiA2MCA8PSBkZWcgPD0gMTYwOgogICAgICAgIHJldHVybiAnYWxseScKICAgIGlmIGRlZyA8PSAyNSBvciBkZWcgPj0gMzQ1OgogICAgICAgIHJldHVybiAnZW5lbXknCiAgICByZXR1cm4gTm9uZSAgICAgICAgICAgICMgcHVycGxlIGNvbG9yYmxpbmQgZXRjLgoKCmRlZiBtYWtlX3RhZyhjb2RlLCBwYXlsb2FkKToKICAgIGlmIGxlbihwYXlsb2FkKSA+PSAweDNGOgogICAgICAgIHJldHVybiBzdHJ1Y3QucGFjaygnPEhJJywgKGNvZGUgPDwgNikgfCAweDNGLCBsZW4ocGF5bG9hZCkpICsgcGF5bG9hZAogICAgcmV0dXJuIHN0cnVjdC5wYWNrKCc8SCcsIChjb2RlIDw8IDYpIHwgbGVuKHBheWxvYWQpKSArIHBheWxvYWQKCgpkZWYgcmVjb2xvcihzd2ZfYnl0ZXMpOgogICAgc2lnID0gc3dmX2J5dGVzWzozXQogICAgaWYgc2lnIG5vdCBpbiAoYidDV1MnLCAnQ1dTJyk6CiAgICAgICAgcmFpc2UgVmFsdWVFcnJvcignZXhwZWN0ZWQgemxpYi1jb21wcmVzc2VkIFNXRiAoQ1dTKScpCiAgICB2ZXJzaW9uID0gc3dmX2J5dGVzWzNdIGlmIGlzaW5zdGFuY2Uoc3dmX2J5dGVzWzNdLCBpbnQpIGVsc2Ugb3JkKHN3Zl9ieXRlc1szXSkKICAgIGJvZHkgPSBieXRlYXJyYXkoemxpYi5kZWNvbXByZXNzKHN3Zl9ieXRlc1s4Ol0pKQoKICAgIGhlYWRlcl9lbmQgPSBza2lwX3JlY3QoYm9keSwgMCkgKyA0ICAgICMgcmVjdCArIGZyYW1lcmF0ZSArIGZyYW1lY291bnQKICAgIHBhdGNoZWRfc29saWRzID0gW10KICAgIGJpdG1hcF9qb2JzID0gW10gICAgICAgICAgICAgICAgICAgICAgICMgKHRhZ19wb3MsIGRhdGFfcG9zLCBsZW5ndGgsIGtpbmQpCgogICAgZm9yIGNvZGUsIHRhZ19wb3MsIGRhdGFfcG9zLCBsZW5ndGggaW4gaXRlcl90YWdzKGJ5dGVzKGJvZHkpLCBoZWFkZXJfZW5kKToKICAgICAgICBpZiBjb2RlIGluICgyLCAyMiwgMzIsIDgzKTogICAgICAgICMgRGVmaW5lU2hhcGUgMS4uNAogICAgICAgICAgICB2ZXIgPSB7MjogMSwgMjI6IDIsIDMyOiAzLCA4MzogNH1bY29kZV0KICAgICAgICAgICAgdHJ5OgogICAgICAgICAgICAgICAgZmlsbHMgPSBzb2xpZF9maWxsX29mZnNldHMoYnl0ZXMoYm9keSksIGRhdGFfcG9zLCB2ZXIpCiAgICAgICAgICAgIGV4Y2VwdCBWYWx1ZUVycm9yOgogICAgICAgICAgICAgICAgY29udGludWUKICAgICAgICAgICAgZm9yIG9mZiwgcmdiIGluIGZpbGxzOgogICAgICAgICAgICAgICAgaWYgcmdiID09IFNSQ19TT0xJRF9BTExZOgogICAgICAgICAgICAgICAgICAgIGJvZHlbb2ZmOm9mZiArIDNdID0gYnl0ZWFycmF5KFRPVVJOX0FMTFkpCiAgICAgICAgICAgICAgICAgICAgcGF0Y2hlZF9zb2xpZHMuYXBwZW5kKCgnYWxseScsIG9mZikpCiAgICAgICAgICAgICAgICBlbGlmIHJnYiA9PSBTUkNfU09MSURfRU5FTVk6CiAgICAgICAgICAgICAgICAgICAgYm9keVtvZmY6b2ZmICsgM10gPSBieXRlYXJyYXkoVE9VUk5fRU5FTVkpCiAgICAgICAgICAgICAgICAgICAgcGF0Y2hlZF9zb2xpZHMuYXBwZW5kKCgnZW5lbXknLCBvZmYpKQogICAgICAgIGVsaWYgY29kZSA9PSAzNjogICAgICAgICAgICAgICAgICAgIyBEZWZpbmVCaXRzTG9zc2xlc3MyCiAgICAgICAgICAgIGZtdCA9IF91OChib2R5LCBkYXRhX3BvcyArIDIpCiAgICAgICAgICAgIGlmIGZtdCA9PSA1OgogICAgICAgICAgICAgICAgYml0bWFwX2pvYnMuYXBwZW5kKCh0YWdfcG9zLCBkYXRhX3BvcywgbGVuZ3RoKSkKCiAgICAjIHJlYnVpbGQgYml0bWFwcyBiYWNrLXRvLWZyb250IHNvIGVhcmxpZXIgb2Zmc2V0cyBzdGF5IHZhbGlkCiAgICByZWNvbG9yZWRfYml0bWFwcyA9IFtdCiAgICBmb3IgdGFnX3BvcywgZGF0YV9wb3MsIGxlbmd0aCBpbiByZXZlcnNlZChiaXRtYXBfam9icyk6CiAgICAgICAgaGVhZCA9IGJ5dGVzKGJvZHlbZGF0YV9wb3M6ZGF0YV9wb3MgKyA3XSkgICAgICAgICAgIyBpZCwgZm10LCB3LCBoCiAgICAgICAgcGl4ZWxzID0gemxpYi5kZWNvbXByZXNzKGJ5dGVzKGJvZHlbZGF0YV9wb3MgKyA3OmRhdGFfcG9zICsgbGVuZ3RoXSkpCiAgICAgICAga2luZCA9IGNsYXNzaWZ5X2JpdG1hcChieXRlYXJyYXkocGl4ZWxzKSkKICAgICAgICBpZiBraW5kID09ICdhbGx5JzoKICAgICAgICAgICAgcGl4ZWxzID0gaHVlX3RyYW5zZm9ybShieXRlYXJyYXkocGl4ZWxzKSwgU1JDX1NISU5FX0FMTFksIFRPVVJOX0FMTFkpCiAgICAgICAgZWxpZiBraW5kID09ICdlbmVteSc6CiAgICAgICAgICAgIHBpeGVscyA9IGh1ZV90cmFuc2Zvcm0oYnl0ZWFycmF5KHBpeGVscyksIFNSQ19TSElORV9FTkVNWSwgVE9VUk5fRU5FTVkpCiAgICAgICAgZWxzZToKICAgICAgICAgICAgY29udGludWUKICAgICAgICBiaWQgPSBzdHJ1Y3QudW5wYWNrX2Zyb20oJzxIJywgaGVhZCwgMClbMF0KICAgICAgICByZWNvbG9yZWRfYml0bWFwcy5hcHBlbmQoKGJpZCwga2luZCkpCiAgICAgICAgbmV3X3BheWxvYWQgPSBoZWFkICsgemxpYi5jb21wcmVzcyhwaXhlbHMsIDkpCiAgICAgICAgbmV3X3RhZyA9IG1ha2VfdGFnKDM2LCBuZXdfcGF5bG9hZCkKICAgICAgICB0YWdfaGVhZGVyID0gZGF0YV9wb3MgLSB0YWdfcG9zCiAgICAgICAgYm9keVt0YWdfcG9zOmRhdGFfcG9zICsgbGVuZ3RoXSA9IG5ld190YWcKCiAgICBuZXdfYm9keSA9IGJ5dGVzKGJvZHkpCiAgICBvdXQgPSAoYidDV1MnICsgc3RydWN0LnBhY2soJ0InLCB2ZXJzaW9uKSArCiAgICAgICAgICAgc3RydWN0LnBhY2soJzxJJywgOCArIGxlbihuZXdfYm9keSkpICsgemxpYi5jb21wcmVzcyhuZXdfYm9keSwgOSkpCiAgICByZXR1cm4gb3V0LCBwYXRjaGVkX3NvbGlkcywgcmVjb2xvcmVkX2JpdG1hcHMKCgpkZWYgbWFpbigpOgogICAgaWYgbGVuKHN5cy5hcmd2KSAhPSAzOgogICAgICAgIHByaW50KF9fZG9jX18gb3IgJ3VzYWdlOiByZWNvbG9yX3BsYXllcnNIZWFsdGgucHkgPGluLnN3Zj4gPG91dC5zd2Y+JykKICAgICAgICBzeXMuZXhpdCgxKQogICAgc3JjLCBkc3QgPSBzeXMuYXJndlsxXSwgc3lzLmFyZ3ZbMl0KICAgIHdpdGggb3BlbihzcmMsICdyYicpIGFzIGY6CiAgICAgICAgZGF0YSA9IGYucmVhZCgpCiAgICBvdXQsIHNvbGlkcywgYml0bWFwcyA9IHJlY29sb3IoZGF0YSkKICAgIGlmIGxlbihzb2xpZHMpIDwgMjoKICAgICAgICByYWlzZSBTeXN0ZW1FeGl0KCdGQUlMRUQ6IGV4cGVjdGVkID49MiBzb2xpZCBwYXRjaGVzIChhbGx5K2VuZW15KSwgZ290ICVyJyAlIHNvbGlkcykKICAgIGlmIGxlbihiaXRtYXBzKSA8IDI6CiAgICAgICAgcmFpc2UgU3lzdGVtRXhpdCgnRkFJTEVEOiBleHBlY3RlZCA+PTIgYml0bWFwIHJlY29sb3JzIChhbGx5K2VuZW15KSwgZ290ICVyJyAlIGJpdG1hcHMpCiAgICB3aXRoIG9wZW4oZHN0LCAnd2InKSBhcyBmOgogICAgICAgIGYud3JpdGUob3V0KQogICAgcHJpbnQoJ3JlY29sb3JlZCBPSzogc29saWRzPSVyIGJpdG1hcHM9JXIgLT4gJXMgKCVkIGJ5dGVzKScgJSAoc29saWRzLCBiaXRtYXBzLCBkc3QsIGxlbihvdXQpKSkKCgppZiBfX25hbWVfXyA9PSAnX19tYWluX18nOgogICAgbWFpbigpCg=='
PLAYERSHEALTH_SRC_SWF_B64 = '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'

# view aliases MUST match components registered inside the bundled SWFs
EARS_INJECTOR = 'PlayersHealthInjector'
EARS_VIEW = 'PlayersHealthUI'
TEAM_INJECTOR = 'TeamHealthBattleInjector'
TEAM_VIEW = 'TeamHealthBattleView'


def _res_mods_version_dir():
    """Auto-detect the version directory under res_mods (e.g. '1.44.0.0')."""
    import re as _re
    base = os.path.join(os.getcwd(), 'res_mods')
    if not os.path.isdir(base):
        return '1.44.0.0'
    best = None
    for name in os.listdir(base):
        if _re.match(r'^\d+\.\d+\.\d+\.\d+$', name) and os.path.isdir(os.path.join(base, name)):
            if best is None or name > best:
                best = name
    return best or '1.44.0.0'


def _write_ear_dds(rgba, name):
    """Write a 4x4 solid-color DDS to res_mods so Flash <img> can load it.
    Uses the proven white DDS template, swapping only the 16 BGRA pixels."""
    import base64 as _b64
    import struct as _struct
    try:
        tpl = bytearray(_b64.b64decode(WHITE_DDS_B64))
        if len(tpl) != 192:
            return
        r, g, b, a = rgba
        tpl[128:] = _struct.pack('<BBBB', b, g, r, a) * 16
        out_dir = os.path.join(os.getcwd(), 'res_mods', _res_mods_version_dir(), 'gui', 'maps')
        if not os.path.exists(out_dir):
            os.makedirs(out_dir)
        out_path = os.path.join(out_dir, name)
        with open(out_path, 'wb') as f:
            f.write(bytes(tpl))
        log('wrote ear DDS %s rgba=%s -> %s' % (name, rgba[:3], out_path))
    except Exception:
        logerr('write ear DDS failed:\n%s' % traceback.format_exc())


EARS_SWF_NAME = 'krysys_ears.swf'


def _recolor_ear_swf(ally_rgb, enemy_rgb):
    """Recolor playersHealth.swf at runtime with config colors and write to
    res_mods as krysys_ears.swf (fixed name).  The .mtmod bundles a default-
    colored krysys_ears.swf so Scaleform VFS can find it on first launch;
    this write overrides it in res_mods for the next launch."""
    try:
        import base64 as _b64
        rc_src = _b64.b64decode(RECOLOR_PY_B64)
        rc = {'__file__': __file__, '__name__': 'recolor_playersHealth_runtime'}
        exec rc_src in rc
        ally = (int(ally_rgb[0]), int(ally_rgb[1]), int(ally_rgb[2]))
        enemy = (int(enemy_rgb[0]), int(enemy_rgb[1]), int(enemy_rgb[2]))
        rc['TOURN_ALLY'] = ally
        rc['TOURN_ENEMY'] = enemy
        swf_data = _b64.b64decode(PLAYERSHEALTH_SRC_SWF_B64)
        recolored, solids, bitmaps = rc['recolor'](swf_data)
        if len(solids) < 2 or len(bitmaps) < 2:
            logerr('recolor ear SWF incomplete: solids=%r bitmaps=%r' % (solids, bitmaps))
            return False
        out_dir = os.path.join(os.getcwd(), 'res_mods', _res_mods_version_dir(), 'gui', 'flash')
        if not os.path.exists(out_dir):
            os.makedirs(out_dir)
        out_path = os.path.join(out_dir, EARS_SWF_NAME)
        with open(out_path, 'wb') as f:
            f.write(recolored)
        log('recolor ear SWF OK: ally=%s enemy=%s -> %s' % (ally, enemy, out_path))
        return True
    except Exception:
        logerr('recolor ear SWF failed:\n%s' % traceback.format_exc())
        return False


def _cleanup_old_ear_swfs():
    """Remove old hash-named krysys_ears_<hash>.swf files from res_mods."""
    try:
        import glob as _gl
        flash_dir = os.path.join(os.getcwd(), 'res_mods', _res_mods_version_dir(), 'gui', 'flash')
        for old in _gl.glob(os.path.join(flash_dir, 'krysys_ears_*.swf')):
            os.remove(old)
            log('removed old ear SWF: %s' % old)
    except Exception:
        pass


def log(msg):
    logger.info('[HPSport] %s', msg)


def logerr(msg):
    logger.error('[HPSport] %s', msg)


DEFAULT_CONFIG = {
    'enable': True,
    'top': {
        'enable': False,
        'topYPx': 16,
        'topXOffsetPx': 215,
        'font': 'default_big.font',
        'allyTextColor': [255, 255, 255, 255],
        'enemyTextColor': [255, 255, 255, 255]
    },
    'nativebar': {
        'enable': True,
        'dumpChildren': True,
        'showNativeBars': True,
        'hideNativeDiamonds': False,
        'barThickPx': 42,
        'barFullWPx': 248,
        'barInnerGapPx': 50,
        'scoreOffsetYPx': 8,
        'supremacyOffsetYPx': 6,
        'captureOffsetYPx': 32,
        'supremacyColorEnable': True,
        'barTopYPx': 9,
        'sumTFAllyX': -316,
        'sumTFEnemyX': 244,
        'sumTFY': 11,
        'sumTFScale': 1.4,
        'barColorAlly': [68, 114, 196, 255],
        'barColorEnemy': [185, 66, 66, 255],
        'gradient': False,
        'allyBarOffsetXPx': 0,
        'enemyBarOffsetXPx': 0,
        'diamondsOffsetYPx': 39,
        'sumEnable': False,
        'sumYPx': 16,
        'sumXOffsetPx': 215,
        'sumFont': 'default_big.font',
        'sumColor': [255, 255, 255, 255]
    },
    'topbar': {
        'enable': False,
        'hideNativeDiamonds': False,
        'yPx': 24,
        'barWidthPx': 282,
        'barHeightPx': 48,
        'centerGapPx': 56,
        'sumInsetPx': 38,
        'basePadPx': 5,
        'plateMaterialFX': 'BLEND',
        'opacityLayers': 4,
        'diamondsOffsetYPx': 44,
        'hideNativeHpStrips': True,
        'centerBaseEnable': False,
        'trackEnable': True,
        'trackTexture': 'gui/maps/krysys_track.dds',
        'centerBaseHeightPx': 30,
        'allyTexture': 'gui/maps/krysys_ally.dds',
        'enemyTexture': 'gui/maps/krysys_enemy.dds',
        'baseTexture': 'gui/maps/krysys_dark.dds',
        'font': 'default_big.font',
        'textColor': [255, 255, 255, 255],
        'teamNames': {
            'enable': False,
            'ally': '',
            'enemy': '',
            'font': 'default_medium.font',
            'insetPx': 14,
            'allyColor': [235, 240, 255, 255],
            'enemyColor': [255, 235, 235, 255]
        }
    },
    'team': {
        'enable': False,
        'skin': 'wgl',
        'displayMainGun': False,
        'displayDamage': False,
        'displayDifference': False,
        'texts': {}
    },
    'ears': {
        'enable': True,
        'hideDeadPlayers': True,
        'displayByALT': False,
        'gradient': True,
        'left': {
            'healthBar': {'enable': True, 'skin': 'shine', 'size': [46, 17], 'position': [63, 5]},
            'label': {'enable': True, 'size': [46, 17], 'position': [63, 3],
                      'text': '<p align="center"><font face="$TitleFont" size="13" color="#FFFFFF"><b>{{hp_current}}</b></font></p>'}
        },
        'right': {
            'healthBar': {'enable': True, 'skin': 'shine', 'size': [46, 17], 'position': [-110, 5]},
            'label': {'enable': True, 'size': [46, 17], 'position': [-110, 3],
                      'text': '<p align="center"><font face="$TitleFont" size="13" color="#FFFFFF"><b>{{hp_current}}</b></font></p>'}
        },
        'shadow': {'enable': True, 'distance': 0, 'angle': 0, 'color': '000000',
                   'alpha': 100, 'blur': 3, 'strength': 3}
    }
}


# ---------------------------------------------------------------- MSA

_MSA_LANG = 0  # 0=Русский, 1=English

_MSA_L10N = {
    'en': {
        'modName': 'HP Sport',
        'language': 'Language',
        'language_tooltip': '{HEADER}Language{/HEADER}{BODY}Changes after reopening settings{/BODY}',
        'enable': 'Enable mod',
        'allyColor': 'Ally color (bars, ears, supremacy)',
        'enemyColor': 'Enemy color (bars, ears, supremacy)',
        'supremacyColor': 'Tint supremacy arrows',
        'earBars': 'HP bars in ears',
        'hint': 'Hint',
        'barThick': 'Team HP bar thickness (px)',
        'barWidth': 'Team HP bar width (px)',
        'allyBarX': 'Ally bar X offset',
        'enemyBarX': 'Enemy bar X offset',
        'diamondsY': 'Vehicle type diamonds Y offset',
        'supremacyY': 'Supremacy arrow Y offset',
        'scoreY': 'Team score Y offset',
        'reset': 'Reset',
        'reset_tooltip': '{HEADER}Reset{/HEADER}{BODY}Resets all settings to defaults. Reopen this window to see updated values.{/BODY}',
    },
    'ru': {
        'modName': u'ХП Спорт',
        'language': u'Язык',
        'language_tooltip': u'{HEADER}Язык{/HEADER}{BODY}Язык обновляется после перезахода в настройки{/BODY}',
        'enable': u'Включить мод',
        'allyColor': u'Цвет союзников (полосы, уши, превосходство)',
        'enemyColor': u'Цвет врагов (полосы, уши, превосходство)',
        'supremacyColor': u'Красить стрелки превосходства',
        'earBars': u'Полосы ХП в ушах',
        'hint': u'Подсказка',
        'barThick': u'Толщина полос общего ХП команд',
        'barWidth': u'Ширина полос общего ХП команд',
        'allyBarX': u'Смещение полос союзников по Х',
        'enemyBarX': u'Смещение полос врагов по Х',
        'diamondsY': u'Отступ ромбов (тип техники) по Y',
        'supremacyY': u'Отступ стрелки превосходства по Y',
        'scoreY': u'Отступ счёта команд по Y',
        'reset': u'Сбросить',
        'reset_tooltip': u'{HEADER}Сбросить{/HEADER}{BODY}Сбрасывает все настройки по умолчанию. Для обновления отображения сброшенных значений нужно перезайти в окно настроек.{/BODY}',
    },
}
_MSA_LANG_OPTIONS = [u'Русский', 'English']
_MSA_LANG_CODES = ['ru', 'en']


def _msa_l10n(key, default=''):
    lang = _MSA_LANG_CODES[_MSA_LANG] if 0 <= _MSA_LANG < len(_MSA_LANG_CODES) else 'en'
    data = _MSA_L10N.get(lang, {})
    if key in data:
        return data[key]
    return _MSA_L10N.get('en', {}).get(key, default)


def _rgba_to_hex(rgba):
    r, g, b = rgba[0], rgba[1], rgba[2]
    return '#%02X%02X%02X' % (int(r), int(g), int(b))


def _hex_to_rgb(hexc):
    h = hexc.lstrip('#')
    if len(h) == 6:
        return [int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255]
    return [255, 255, 255, 255]


def _createMSATemplate():
    nb = g_configMgr.cfg.get('nativebar', DEFAULT_CONFIG.get('nativebar', {}))
    _reset_btn = msa_templates.createButton(text=_msa_l10n('reset', 'Reset'), width=80, height=22, offsetTop=26, offsetLeft=0)
    return {
        'modDisplayName': _msa_l10n('modName', 'HP Sport'),
        'enabled': True,
        'settingsVersion': MSA_SETTINGS_VERSION,
        'column1': [
            msa_templates.createDropdown(
                text=_msa_l10n('language', 'Language'),
                varName='language',
                options=_MSA_LANG_OPTIONS,
                value=_MSA_LANG,
                tooltip=_msa_l10n('language_tooltip', '')
            ),
            msa_templates.createColorChoice(
                text=_msa_l10n('allyColor', 'Ally color'),
                varName='barColorAlly',
                value=_rgba_to_hex(nb.get('barColorAlly', [68, 114, 196, 255]))
            ),
            msa_templates.createColorChoice(
                text=_msa_l10n('enemyColor', 'Enemy color'),
                varName='barColorEnemy',
                value=_rgba_to_hex(nb.get('barColorEnemy', [185, 66, 66, 255]))
            ),
            msa_templates.createCheckbox(
                text=_msa_l10n('supremacyColor', 'Tint supremacy'),
                varName='supremacyColorEnable',
                value=nb.get('supremacyColorEnable', True)
            ),
            msa_templates.createCheckbox(
                text=_msa_l10n('earBars', 'HP bars in ears'),
                varName='earBars',
                value=g_configMgr.cfg.get('ears', {}).get('enable', True)
            ),
            msa_templates.createSlider(
                text=_msa_l10n('allyBarX', 'Ally bar X offset'),
                varName='allyBarOffsetXPx',
                value=float(nb.get('allyBarOffsetXPx', 0)),
                min=-100.0, max=100.0, interval=1.0, format='{{value}}'
            ),
            msa_templates.createSlider(
                text=_msa_l10n('enemyBarX', 'Enemy bar X offset'),
                varName='enemyBarOffsetXPx',
                value=float(nb.get('enemyBarOffsetXPx', 0)),
                min=-100.0, max=100.0, interval=1.0, format='{{value}}'
            ),
        ],
        'column2': [
            msa_templates.createSlider(
                text=_msa_l10n('barThick', 'Team HP bar thickness (px)'),
                varName='barThickPx',
                value=float(nb.get('barThickPx', 42)),
                min=10.0, max=80.0, interval=1.0, format='{{value}}'
            ),
            msa_templates.createSlider(
                text=_msa_l10n('barWidth', 'Team HP bar width (px)'),
                varName='barFullWPx',
                value=float(nb.get('barFullWPx', 248)),
                min=100.0, max=400.0, interval=1.0, format='{{value}}'
            ),
            msa_templates.createSlider(
                text=_msa_l10n('supremacyY', 'Supremacy arrow Y offset'),
                varName='supremacyOffsetYPx',
                value=float(nb.get('supremacyOffsetYPx', 6)),
                min=-50.0, max=50.0, interval=1.0, format='{{value}}'
            ),
            msa_templates.createSlider(
                text=_msa_l10n('diamondsY', 'Vehicle class diamonds Y offset'),
                varName='diamondsOffsetYPx',
                value=float(nb.get('diamondsOffsetYPx', 39)),
                min=0.0, max=100.0, interval=1.0, format='{{value}}'
            ),
            msa_templates.createSlider(
                text=_msa_l10n('scoreY', 'Team score Y offset'),
                varName='scoreOffsetYPx',
                value=float(nb.get('scoreOffsetYPx', 8)),
                min=-20.0, max=40.0, interval=1.0, format='{{value}}',
                button=_reset_btn
            ),
            msa_templates.createLabel(
                text=_msa_l10n('hint', 'Hint'),
                tooltip=_msa_l10n('reset_tooltip', '')
            ),
        ]
    }


_DEFAULT_ALLY_COLOR = [68, 114, 196, 255]
_DEFAULT_ENEMY_COLOR = [185, 66, 66, 255]


def _onMSAButtonClicked(linkage, varName, value):
    try:
        import copy
        default_nb = copy.deepcopy(DEFAULT_CONFIG.get('nativebar', {}))
        default_ears = copy.deepcopy(DEFAULT_CONFIG.get('ears', {}))
        nb = g_configMgr.cfg.setdefault('nativebar', {})
        nb.clear()
        nb.update(default_nb)
        ears = g_configMgr.cfg.setdefault('ears', {})
        ears['enable'] = default_ears.get('enable', True)
        g_configMgr.save()
        log('MSA button: reset all settings to defaults')
        if _hasMSA:
            try:
                msa = g_modsSettingsApi
                ally_hex = _rgba_to_hex(default_nb['barColorAlly']).lstrip('#')
                enemy_hex = _rgba_to_hex(default_nb['barColorEnemy']).lstrip('#')
                new_settings = {
                    'enabled': True,
                    'language': _MSA_LANG,
                    'barColorAlly': ally_hex,
                    'barColorEnemy': enemy_hex,
                    'supremacyColorEnable': default_nb['supremacyColorEnable'],
                    'earBars': default_ears.get('enable', True),
                    'barThickPx': float(default_nb['barThickPx']),
                    'barFullWPx': float(default_nb['barFullWPx']),
                    'allyBarOffsetXPx': float(default_nb['allyBarOffsetXPx']),
                    'enemyBarOffsetXPx': float(default_nb['enemyBarOffsetXPx']),
                    'diamondsOffsetYPx': float(default_nb['diamondsOffsetYPx']),
                    'supremacyOffsetYPx': float(default_nb['supremacyOffsetYPx']),
                    'scoreOffsetYPx': float(default_nb['scoreOffsetYPx']),
                }
                settings = msa.state.get('settings', {})
                if MSA_LINKAGE in settings:
                    settings[MSA_LINKAGE].update(new_settings)
                tmpl = msa.state.get('templates', {}).get(MSA_LINKAGE)
                if tmpl is not None:
                    for col_key in ('column1', 'column2'):
                        for comp in tmpl.get(col_key, []):
                            vn = comp.get('varName')
                            if vn in new_settings:
                                comp['value'] = new_settings[vn]
                msa.saveState()
            except Exception:
                logerr('MSA button: state update failed:\n%s' % traceback.format_exc())
    except Exception:
        logerr('MSA button handler failed:\n%s' % traceback.format_exc())


def _onMSASettingsChanged(linkage, newSettings):
    global _MSA_LANG
    try:
        nb = g_configMgr.cfg.setdefault('nativebar', {})
        ears = g_configMgr.cfg.setdefault('ears', {})
        oldLang = _MSA_LANG
        if 'language' in newSettings:
            _MSA_LANG = int(newSettings['language'])
            g_configMgr.cfg['msaLanguage'] = _MSA_LANG
        if 'enable' in newSettings:
            g_configMgr.cfg['enable'] = newSettings['enable']
        if 'barColorAlly' in newSettings:
            nb['barColorAlly'] = _hex_to_rgb(newSettings['barColorAlly'])
        if 'barColorEnemy' in newSettings:
            nb['barColorEnemy'] = _hex_to_rgb(newSettings['barColorEnemy'])
        if 'supremacyColorEnable' in newSettings:
            nb['supremacyColorEnable'] = newSettings['supremacyColorEnable']
        if 'earBars' in newSettings:
            ears['enable'] = newSettings['earBars']
        if 'barThickPx' in newSettings:
            nb['barThickPx'] = int(newSettings['barThickPx'])
        if 'barFullWPx' in newSettings:
            nb['barFullWPx'] = int(newSettings['barFullWPx'])
        if 'allyBarOffsetXPx' in newSettings:
            nb['allyBarOffsetXPx'] = int(newSettings['allyBarOffsetXPx'])
        if 'enemyBarOffsetXPx' in newSettings:
            nb['enemyBarOffsetXPx'] = int(newSettings['enemyBarOffsetXPx'])
        if 'diamondsOffsetYPx' in newSettings:
            nb['diamondsOffsetYPx'] = int(newSettings['diamondsOffsetYPx'])
        if 'supremacyOffsetYPx' in newSettings:
            nb['supremacyOffsetYPx'] = int(newSettings['supremacyOffsetYPx'])
        if 'scoreOffsetYPx' in newSettings:
            nb['scoreOffsetYPx'] = int(newSettings['scoreOffsetYPx'])
        g_configMgr.save()
        log('MSA settings applied and saved')
        if oldLang != _MSA_LANG and _hasMSA:
            try:
                newTpl = _createMSATemplate()
                g_modsSettingsApi.state['templates'][MSA_LINKAGE] = newTpl
                g_modsSettingsApi.saveState()
            except Exception:
                pass
    except Exception:
        logerr('MSA settings apply failed:\n%s' % traceback.format_exc())


def _initMSA():
    global _MSA_LANG
    if not _hasMSA:
        log('ModsSettingsAPI not available, using config.json only')
        return
    try:
        _MSA_LANG = int(g_configMgr.cfg.get('msaLanguage', 0))
        g_modsSettingsApi.setModTemplate(
            linkage=MSA_LINKAGE,
            template=_createMSATemplate(),
            callback=_onMSASettingsChanged,
            buttonHandler=_onMSAButtonClicked
        )
        log('ModsSettingsAPI template registered (lang=%s)' % _MSA_LANG)
    except Exception:
        logerr('ModsSettingsAPI init failed:\n%s' % traceback.format_exc())


def _merge_defaults(cfg, defaults):
    changed = False
    for key, value in defaults.items():
        if key not in cfg:
            import copy
            cfg[key] = copy.deepcopy(value)
            changed = True
        elif isinstance(value, dict) and isinstance(cfg.get(key), dict):
            if _merge_defaults(cfg[key], value):
                changed = True
    return changed


class ConfigManager(object):

    def __init__(self, filepath):
        self.filepath = filepath
        self.cfg = {}
        self.load()

    def load(self):
        self._check_dirs()
        try:
            with codecs.open(self.filepath, 'r', 'utf-8') as f:
                self.cfg = json.load(f)
        except (IOError, ValueError):
            log('config missing or invalid, using defaults')
            self.cfg = {}
        if _merge_defaults(self.cfg, DEFAULT_CONFIG):
            self.save()

    def _check_dirs(self):
        d = os.path.dirname(self.filepath)
        parent = os.path.dirname(d)
        for p in (parent, d):
            if not os.path.exists(p):
                os.makedirs(p)

    def save(self):
        try:
            with codecs.open(self.filepath, 'w', 'utf-8') as f:
                json.dump(self.cfg, f, indent=4, ensure_ascii=False, sort_keys=True)
        except IOError:
            logerr('cannot save config: %s' % self.filepath)


def override(holder, name):
    def decorator(wrapper):
        orig = getattr(holder, name)

        def wrapped(*a, **kw):
            return wrapper(orig, *a, **kw)

        setattr(holder, name, wrapped)
        return wrapped

    return decorator


class VehiclesTracker(object):
    sessionProvider = dependency.descriptor(IBattleSessionProvider)

    def __init__(self):
        self.started = False
        self.vehicles = {}
        self.playerTeam = 0
        self.updated = Event()

    def start(self):
        try:
            arenaDP = self.sessionProvider.getArenaDP()
            vInfoVO = arenaDP.getVehicleInfo()
            self.playerTeam = vInfoVO.team
        except Exception:
            logerr('tracker start failed:\n%s' % traceback.format_exc())
            return
        self.vehicles = {}
        self.started = True
        self.rebuild()
        arena = avatar_getter.getArena()
        if arena:
            arena.onNewVehicleListReceived += self.onNewVehicleListReceived
            arena.onVehicleAdded += self.onVehicleAdded
            arena.onVehicleUpdated += self.onVehicleUpdated
            arena.onVehicleKilled += self.onVehicleKilled
        log('tracker started, playerTeam=%s' % self.playerTeam)

    def stop(self):
        self.started = False
        self.vehicles = {}
        arena = avatar_getter.getArena()
        if arena:
            arena.onNewVehicleListReceived -= self.onNewVehicleListReceived
            arena.onVehicleAdded -= self.onVehicleAdded
            arena.onVehicleUpdated -= self.onVehicleUpdated
            arena.onVehicleKilled -= self.onVehicleKilled
        log('tracker stopped')

    def onNewVehicleListReceived(self):
        if self.started:
            self.rebuild()

    def onVehicleAdded(self, vehicleID):
        if self.started:
            self.rebuild(vehicleID)

    def onVehicleUpdated(self, vehicleID):
        if self.started:
            self.rebuild(vehicleID)

    def onVehicleKilled(self, victimID, *a, **kw):
        if not self.started:
            return
        victim = self.vehicles.get(victimID)
        if victim is None:
            return
        if victim['health'] > 0 or victim['alive']:
            victim['health'] = 0
            victim['alive'] = False
            self.updated()

    def onHealthChanged(self, vehicleID, newHealth):
        if not self.started:
            return
        veh = self.vehicles.get(vehicleID)
        if veh is None:
            return
        health = max(0, newHealth)
        if health != veh['health']:
            veh['health'] = health
            if health <= 0:
                veh['alive'] = False
            self.updated()

    def onVehicleDeath(self, vehicleID):
        if not self.started:
            return
        veh = self.vehicles.get(vehicleID)
        if veh is None:
            return
        if veh['health'] > 0 or veh['alive']:
            veh['health'] = 0
            veh['alive'] = False
            self.updated()

    def rebuild(self, vehicleID=None):
        if not self.started:
            return
        changed = False
        try:
            arenaDP = self.sessionProvider.getArenaDP()
            if vehicleID is not None:
                changed |= self._rebuild_one(arenaDP.getVehicleInfo(vehicleID))
            else:
                for vInfoVO in arenaDP.getVehiclesInfoIterator():
                    changed |= self._rebuild_one(vInfoVO)
        except Exception:
            logerr('rebuild failed:\n%s' % traceback.format_exc())
            return
        if changed:
            self.updated()

    def _rebuild_one(self, vInfoVO):
        if not vInfoVO:
            return False
        vTypeVO = vInfoVO.vehicleType
        if vTypeVO.isObserver:
            return False
        vid = vInfoVO.vehicleID
        changed = False
        veh = self.vehicles.get(vid)
        if veh is None:
            veh = self.vehicles[vid] = {
                'team': vInfoVO.team,
                'health': 0,
                'maxHealth': 0,
                'alive': vInfoVO.isAlive()
            }
            changed = True
        maxHealth = vTypeVO.maxHealth or 0
        if maxHealth != veh['maxHealth']:
            veh['maxHealth'] = maxHealth
            changed = True
        health = 0
        if vInfoVO.isAlive():
            health = veh['health'] or veh['maxHealth']
            entity = BigWorld.entity(vid)
            if entity is not None and hasattr(entity, 'health'):
                health = entity.health
        health = max(0, health)
        if health != veh['health']:
            veh['health'] = health
            changed = True
        alive = vInfoVO.isAlive()
        if alive != veh['alive']:
            veh['alive'] = alive
            changed = True
        if veh['team'] != vInfoVO.team:
            veh['team'] = vInfoVO.team
            changed = True
        return changed


g_configMgr = ConfigManager(CONFIG_PATH)
g_tracker = VehiclesTracker()


class BattleEvents(object):
    """Shared battle lifecycle + data events for both flash views."""

    def __init__(self):
        self.onBattleLoaded = SafeEvent()
        self.onBattleClosed = SafeEvent()
        self.updateEarsData = SafeEvent()
        self.updateTeamData = SafeEvent()
        self.onAlternateState = SafeEvent()


g_events = BattleEvents()


def _isEventBattle():
    player = BigWorld.player()
    if not hasattr(player, 'arena') or player.arena is None:
        return False
    return player.arena.guiType == constants.ARENA_GUI_TYPE.EVENT_BATTLES


# ---------------------------------------------------------------- ears view

class PlayersHealthUI(View):

    def __init__(self, *a, **kw):
        super(PlayersHealthUI, self).__init__(*a, **kw)

    def _populate(self):
        super(PlayersHealthUI, self)._populate()
        self._sendSettings()
        g_events.updateEarsData += self._updateData
        g_events.onAlternateState += self._onAlternateState
        g_controller.onEarsViewReady()

    def _dispose(self):
        g_events.updateEarsData -= self._updateData
        g_events.onAlternateState -= self._onAlternateState
        super(PlayersHealthUI, self)._dispose()

    def _updateData(self, data):
        try:
            if self.flashObject is not None:
                self.flashObject.as_playersHealthsUpdateData(data)
        except Exception:
            pass

    def _onAlternateState(self, state=False):
        try:
            if self.flashObject is not None:
                self.flashObject.as_updateHoldALT(state)
        except Exception:
            pass

    def _sendSettings(self):
        fo = getattr(self, 'flashObject', None)
        if fo is None:
            return
        cfg = g_configMgr.cfg.get('ears', {})
        gradient = cfg.get('gradient', True)
        skin = 'shine' if gradient else 'default'
        setting = {'enable': (cfg.get('enable', True)),
           'hideDeadPlayers': (cfg.get('hideDeadPlayers', True)),
           'displayByALT': (cfg.get('displayByALT', False)),
           'shadow': (cfg.get('shadow', DEFAULT_CONFIG['ears']['shadow']))}
        for side in ('left', 'right'):
            sideCfg = cfg.get(side, DEFAULT_CONFIG['ears'][side])
            bar = sideCfg.get('healthBar', {})
            label = sideCfg.get('label', {})
            setting[side] = {'healthBar': {'enable': (bar.get('enable', True)),
                            'skin': skin,
                            'width': (bar.get('size', [46, 17])[0]),
                            'height': (bar.get('size', [46, 17])[1]),
                            'x': (bar.get('position', [0, 5])[0]),
                            'y': (bar.get('position', [0, 5])[1])},
               'label': {'enable': (label.get('enable', True)),
                         'width': (label.get('size', [46, 20])[0]),
                         'height': (label.get('size', [46, 20])[1]),
                         'x': (label.get('position', [0, 4])[0]),
                         'y': (label.get('position', [0, 4])[1])}}
        self.flashObject.as_playersHealthsSetSettings(setting)


# ---------------------------------------------------------------- team view

class TeamHealthBattleInjector(View):

    def _populate(self):
        super(TeamHealthBattleInjector, self)._populate()
        g_events.onBattleClosed += self.destroy

    def _dispose(self):
        g_events.onBattleClosed -= self.destroy
        super(TeamHealthBattleInjector, self)._dispose()

    def destroy(self):
        if self.getState() != EntityState.CREATED:
            return
        super(TeamHealthBattleInjector, self).destroy()


class TeamHealthBattleView(BaseDAAPIComponent):

    def _populate(self):
        super(TeamHealthBattleView, self)._populate()
        g_events.onBattleClosed += self.destroy
        self._sendSettings()
        g_events.updateTeamData += self._updateData
        g_controller.onTeamViewReady()
        for delay in (2.0, 6.0, 12.0):
            BigWorld.callback(delay, self._dumpChildren)

    def _dumpChildren(self):
        try:
            if not self._isDAAPIInited():
                log('wgl dump: DAAPI not inited yet')
                return
            fo = self.flashObject
            if fo is None:
                log('wgl dump: flashObject is None')
                return

            def walk(node, prefix, depth):
                try:
                    n = int(node.numChildren)
                except Exception as e:
                    log('wgl %s: numChildren failed (%r)' % (prefix, e))
                    return
                log('wgl %s: numChildren=%d' % (prefix, n))
                for i in range(n):
                    try:
                        ch = node.getChildAt(i)
                        log('wgl %s[%d] name=%r x=%s y=%s w=%s h=%s vis=%s'
                            % (prefix, i, ch.name, ch.x, ch.y, ch.width, ch.height, ch.visible))
                        if depth > 0:
                            walk(ch, prefix + '.' + str(ch.name), depth - 1)
                    except Exception as e:
                        log('wgl %s[%d]: <error %r>' % (prefix, i, e))

            walk(fo, 'root', 2)
        except Exception:
            logerr('wgl children dump failed:\n%s' % traceback.format_exc())

    def _dispose(self):
        g_events.updateTeamData -= self._updateData
        g_events.onBattleClosed -= self.destroy
        super(TeamHealthBattleView, self)._dispose()

    def destroy(self):
        if self.getState() != EntityState.CREATED:
            return
        super(TeamHealthBattleView, self).destroy()

    def _updateData(self, hp, player, ctx):
        if self._isDAAPIInited() and self.flashObject:
            self.flashObject.as_teamHealthUpdateData(hp, player, ctx)

    def _sendSettings(self):
        if not self._isDAAPIInited() or not self.flashObject:
            return
        cfg = g_configMgr.cfg.get('team', {})
        self.flashObject.as_teamHealthSetSettings({
            'enable': (cfg.get('enable', True) and g_configMgr.cfg.get('enable', True) and not _isEventBattle()),
            'isMtClient': True,
            'skin': (cfg.get('skin', 'wgl')),
            'displayDifference': (cfg.get('displayDifference', False)),
            'displayMainGun': (cfg.get('displayMainGun', False)),
            'displayDamage': (cfg.get('displayDamage', False)),
            'texts': (cfg.get('texts', {}))})


# ---------------------------------------------------------------- native top bar (opaque)

class NativeTopBarView(object):
    """Tournament top bar using the NATIVE frag-correlation-bar's OPAQUE Flash
    HP bars (allyTeamHealthBar / enemyTeamHealthBar) instead of transparent
    BigWorld GUI. The native bars are Flash display objects = fully opaque.
    We show them and restyle via Flash properties. HP sums are GUI.Text
    (also opaque). This eliminates all transparency from the top bar."""

    def __init__(self, configMgr):
        self.configMgr = configMgr
        self._fragbar = None
        self._allyBar = None
        self._enemyBar = None
        self._roots = []
        self._allyText = None
        self._enemyText = None
        self._scrW = 1920.0
        self._scrH = 1080.0
        self._created = False
        self._dumped = False
        self._restyleCount = 0
        self._scoreCenterY = None      # центр поля счёта в координатах фрагбара
        self._allyTF = None            # родные healthTF: текст пишем сами
        self._enemyTF = None
        self._lastAlly = 0
        self._lastEnemy = 0
        self._fracAlly = 1.0           # доли ХП команд: полосы УБЫВАЮТ
        self._fracEnemy = 1.0
        self._knownInstances = set()   # instanceNN фрагбара, уже обработанные

    @property
    def cfg(self):
        return self.configMgr.cfg.get('nativebar', {})

    def _add(self, comp):
        GUI.addRoot(comp)
        self._roots.append(comp)
        return comp

    def _mktext(self, cx, cy, font, colour, hAnchor, depth=0.3):
        t = GUI.Text('')
        t.font = font
        t.colour = tuple(colour)
        t.horizontalAnchor = hAnchor
        t.verticalAnchor = 'CENTER'
        t.position = (cx, cy, depth)
        t.materialFX = 'BLEND'
        t.visible = True
        return self._add(t)

    def attachFragBar(self, fragbarFlashObject):
        """Called from the frag-bar hook when the Flash view is ready."""
        self._fragbar = fragbarFlashObject
        self._scanBars()

    def _scanBars(self):
        if self._fragbar is None:
            return
        try:
            n = int(self._fragbar.numChildren)
            for i in range(n):
                try:
                    ch = self._fragbar.getChildAt(i)
                    name = str(ch.name)
                except Exception:
                    continue
                if name == 'allyTeamHealthBar':
                    self._allyBar = ch
                elif name == 'enemyTeamHealthBar':
                    self._enemyBar = ch
        except Exception:
            logerr('nativebar scan failed:\n%s' % traceback.format_exc())
        if self._allyBar is not None or self._enemyBar is not None:
            log('nativebar: found bars ally=%s enemy=%s' % (self._allyBar is not None, self._enemyBar is not None))

    def _dumpBar(self, bar, label):
        """Dump a native HP bar's properties and children for diagnostic."""
        if bar is None:
            log('nativebar dump %s: bar is None' % label)
            return
        try:
            log('nativebar dump %s: name=%r x=%s y=%s w=%s h=%s scaleX=%s scaleY=%s '
                'visible=%s alpha=%s rotation=%s'
                % (label, str(getattr(bar, 'name', '?')), getattr(bar, 'x', '?'),
                   getattr(bar, 'y', '?'), getattr(bar, 'width', '?'),
                   getattr(bar, 'height', '?'), getattr(bar, 'scaleX', '?'),
                   getattr(bar, 'scaleY', '?'), getattr(bar, 'visible', '?'),
                   getattr(bar, 'alpha', '?'), getattr(bar, 'rotation', '?')))
        except Exception as e:
            log('nativebar dump %s: props failed (%r)' % (label, e))
        try:
            num = int(getattr(bar, 'numChildren', 0))
            log('nativebar dump %s: numChildren=%d' % (label, num))
            for j in range(min(num, 10)):
                try:
                    sub = bar.getChildAt(j)
                    log('nativebar dump %s[%d]: name=%r x=%s y=%s w=%s h=%s scaleX=%s '
                        'scaleY=%s vis=%s'
                        % (label, j, str(getattr(sub, 'name', '?')),
                           getattr(sub, 'x', '?'), getattr(sub, 'y', '?'),
                           getattr(sub, 'width', '?'), getattr(sub, 'height', '?'),
                           getattr(sub, 'scaleX', '?'), getattr(sub, 'scaleY', '?'),
                           getattr(sub, 'visible', '?')))
                    sn = int(getattr(sub, 'numChildren', 0))
                    for k in range(min(sn, 5)):
                        try:
                            sub2 = sub.getChildAt(k)
                            log('nativebar dump %s[%d][%d]: name=%r x=%s y=%s w=%s h=%s '
                                'scaleX=%s scaleY=%s'
                                % (label, j, k, str(getattr(sub2, 'name', '?')),
                                   getattr(sub2, 'x', '?'), getattr(sub2, 'y', '?'),
                                   getattr(sub2, 'width', '?'),
                                   getattr(sub2, 'height', '?'),
                                   getattr(sub2, 'scaleX', '?'),
                                   getattr(sub2, 'scaleY', '?')))
                        except Exception:
                            pass
                except Exception as e:
                    log('nativebar dump %s[%d]: <error %r>' % (label, j, e))
        except Exception as e:
            log('nativebar dump %s: children failed (%r)' % (label, e))

    def create(self):
        if self._created or not self.cfg.get('enable', True):
            return
        try:
            cfg = self.cfg
            # GUI.Text sums (opaque)
            if cfg.get('sumEnable', False):
                width, height = GUI.screenResolution()
                self._scrW = float(width)
                self._scrH = float(height)
                yPx = float(cfg.get('sumYPx', 16))
                xOff = float(cfg.get('sumXOffsetPx', 215))
                cy = 1.0 - 2.0 * yPx / self._scrH
                xAlly = -2.0 * xOff / self._scrW
                xEnemy = 2.0 * xOff / self._scrW
                font = cfg.get('sumFont', 'default_big.font')
                col = cfg.get('sumColor', [255, 255, 255, 255])
                # числа ВНУТРИ полос: от внешнего края текст растёт к центру
                self._allyText = self._mktext(xAlly, cy, font, col, 'LEFT')
                self._enemyText = self._mktext(xEnemy, cy, font, col, 'RIGHT')
            self._created = True
            log('native top bar created (opaque native bars + GUI.Text sums)')
        except Exception:
            logerr('native top bar create failed:\n%s' % traceback.format_exc())
            self.destroy()

    def restyleBars(self):
        """Restyle the native Flash HP bars: HIDE all native visual children,
        then draw our OWN opaque thick rectangle via graphics API that shrinks
        with team HP. This eliminates the native 21px bar peeking through."""
        cfg = self.cfg
        if not cfg.get('enable', True):
            return
        dump = cfg.get('dumpChildren', True) and not self._dumped
        thickPx = float(cfg.get('barThickPx', 42))
        allyCol = cfg.get('barColorAlly', [68, 114, 196, 255])
        enemyCol = cfg.get('barColorEnemy', [185, 66, 66, 255])
        fullW = float(cfg.get('barFullWPx', 248))
        # бейдж преимущества (стрелка) создаётся ДИНАМИЧЕСКИ при перевесе в
        # счёте как instanceNN в корне фрагбара. Ловим новых детей и опускаем
        # на уровень ромбов/полос (diamondsOffsetYPx), не очков.
        diaOff = float(cfg.get('diamondsOffsetYPx', 39))
        if diaOff and self._fragbar is not None:
            try:
                n = int(self._fragbar.numChildren)
                for i in range(n):
                    try:
                        ch = self._fragbar.getChildAt(i)
                        nm = str(ch.name)
                    except Exception:
                        continue
                    if nm.startswith('instance') and nm not in self._knownInstances:
                        self._knownInstances.add(nm)
                        try:
                            ch.y = float(ch.y) + diaOff
                            log('fragbar dynamic child %s moved down by %s (supremacy badge?)' % (nm, diaOff))
                        except Exception:
                            pass
            except Exception:
                pass
        for bar, label, col, frac in (
                (self._allyBar, 'ally', allyCol, self._fracAlly),
                (self._enemyBar, 'enemy', enemyCol, self._fracEnemy)):
            if bar is None:
                continue
            try:
                if dump:
                    self._dumpBar(bar, label)
                if cfg.get('showNativeBars', True):
                    bar.visible = True
                    # HIDE every native visual child so the thin 21px bar
                    # does NOT peek through our thick rectangle. Keep only
                    # healthTF (we write our own text into it).
                    try:
                        num = int(getattr(bar, 'numChildren', 0))
                    except Exception:
                        num = 0
                    for j in range(num):
                        try:
                            sub = bar.getChildAt(j)
                            sname = str(getattr(sub, 'name', ''))
                        except Exception:
                            continue
                        if sname == 'healthTF':
                            # keep visible — we write text into it
                            try:
                                sub.visible = True
                                if label == 'ally':
                                    self._allyTF = sub
                                else:
                                    self._enemyTF = sub
                                tfx = cfg.get('sumTFAllyX' if label == 'ally'
                                              else 'sumTFEnemyX', -316 if label == 'ally' else 244)
                                if tfx is not None:
                                    sub.x = float(tfx)
                                tfy = cfg.get('sumTFY', 11)
                                if tfy is not None:
                                    sub.y = float(tfy)
                                tfs = float(cfg.get('sumTFScale', 1.4))
                                try:
                                    sub.scaleX = tfs
                                    sub.scaleY = tfs
                                except Exception:
                                    pass
                            except Exception as e:
                                log('nativebar %s healthTF show failed: %r' % (label, e))
                            continue
                        if sname == 'diffHpTF':
                            try:
                                sub.visible = False
                            except Exception:
                                pass
                            continue
                        # ALL other children (hpBar, instanceNN visual, etc):
                        # HIDE them so the native 21px bar disappears.
                        try:
                            sub.visible = False
                            # Also hide their sub-children recursively
                            sn = int(getattr(sub, 'numChildren', 0))
                            for k in range(sn):
                                try:
                                    sub.getChildAt(k).visible = False
                                except Exception:
                                    pass
                        except Exception:
                            pass
                    # Draw our OWN thick opaque rectangle on the container.
                    # The container's local coords: x=0 = inner edge (at score).
                    # Ally bar grows LEFT (negative x), enemy grows RIGHT.
                    # We draw from x=0 outward by fullW*frac, centered vertically
                    # around y=8 (native bar center) with thickness thickPx.
                    self._drawThick(bar, label, col, thickPx, fullW * frac)
                    self._pushTFTexts()
                    log('nativebar %s restyled: thickPx=%s frac=%.3f w=%.1f color=%s'
                        % (label, thickPx, frac, fullW * frac, col[:3]))
                else:
                    bar.visible = False
            except Exception as e:
                log('nativebar restyle %s failed: %r' % (label, e))
        if dump:
            self._dumped = True

    def _drawThick(self, displayObj, label, col, thickPx, widthPx):
        """Opaque rectangle on the bar container's graphics.
        If gradient enabled, draws a vertical gradient (lighter top, base bottom).
        x=0 at score: ally grows left, enemy grows right."""
        try:
            g = displayObj.graphics
            try:
                g.clear()
            except Exception:
                pass
            cfg = self.cfg
            gap = float(cfg.get('barInnerGapPx', 50))
            by = float(cfg.get('barTopYPx', 9))
            r, gg, b, a = col
            colorInt = (int(r) << 16) | (int(gg) << 8) | int(b)
            alphaF = float(a) / 255.0
            w = max(0.0, float(widthPx))
            isAlly = (label == 'ally' or label.startswith('ally'))
            useGradient = cfg.get('gradient', False)
            barOffX = float(cfg.get('allyBarOffsetXPx' if isAlly else 'enemyBarOffsetXPx', 0))
            x0 = (-gap - w if isAlly else gap) + barOffX
            drawn = False
            if useGradient:
                try:
                    lightR = min(255, int(r) + 40)
                    lightG = min(255, int(gg) + 40)
                    lightB = min(255, int(b) + 40)
                    lightInt = (lightR << 16) | (lightG << 8) | lightB
                    g.beginGradientFill('linear',
                        [lightInt, colorInt, colorInt],
                        [alphaF, alphaF, alphaF],
                        [0, 128, 255],
                        None)
                    g.drawRect(x0, by, w, thickPx)
                    g.endFill()
                    drawn = True
                except Exception as e:
                    log('nativebar %s gradientFill failed: %r, falling back to solid' % (label, e))
            if not drawn:
                g.beginFill(colorInt, alphaF)
                g.drawRect(x0, by, w, thickPx)
                g.endFill()
        except Exception as e:
            log('nativebar %s graphics.drawRect FAILED: %r' % (label, e))

    def _setColorTransform(self, displayObj, rgba):
        """Apply a solid color tint via flash.geom.ColorTransform / Transform.
        Because DAAPI proxies property access, we try multiple approaches."""
        # Approach 1: direct transform.colorTransform assignment
        try:
            tr = displayObj.transform
            # Build a ColorTransform-like object via the bridge
            # flash.geom.ColorTransform(redMult, greenMult, blueMult, alphaMult,
            #                            redOffset, greenOffset, blueOffset, alphaOffset)
            # For a solid color tint we use multiplier=0, offset=channel
            r, g, b, a = rgba
            ct = tr.colorTransform
            # colorTransform has: redMultiplier, greenMultiplier, blueMultiplier,
            # alphaMultiplier, redOffset, greenOffset, blueOffset, alphaOffset
            ct.redMultiplier = 0.0
            ct.greenMultiplier = 0.0
            ct.blueMultiplier = 0.0
            ct.alphaMultiplier = 1.0
            ct.redOffset = float(r)
            ct.greenOffset = float(g)
            ct.blueOffset = float(b)
            ct.alphaOffset = 0.0
            tr.colorTransform = ct
            return
        except Exception:
            pass
        # Approach 2: if colorTransform not settable, try filters (ColorMatrixFilter)
        try:
            r, g, b, a = [c / 255.0 for c in rgba]
            matrix = [
                0, 0, 0, 0, r,
                0, 0, 0, 0, g,
                0, 0, 0, 0, b,
                0, 0, 0, 1.0, 0,
            ]
            # Cannot easily construct a flash.filters.ColorMatrixFilter through
            # DAAPI proxy. Log so we know this path was attempted.
            log('nativebar colorTransform approach1 failed, filters not supported via DAAPI')
        except Exception:
            pass

    @staticmethod
    def _fmt(value):
        try:
            return '{:,}'.format(int(value)).replace(',', ' ')
        except Exception:
            return str(value)

    def _pushTFTexts(self):
        for tf, val, label in ((self._allyTF, self._lastAlly, 'ally'),
                               (self._enemyTF, self._lastEnemy, 'enemy')):
            if tf is None:
                continue
            try:
                tf.text = self._fmt(val)
            except Exception as e:
                log('nativebar %s healthTF text failed: %r' % (label, e))

    def update(self, ally, enemy, allyMax=0, enemyMax=0):
        if not self._created:
            return
        self._lastAlly = ally
        self._lastEnemy = enemy
        fa = min(1.0, float(ally) / allyMax) if allyMax else 1.0
        fe = min(1.0, float(enemy) / enemyMax) if enemyMax else 1.0
        changed = (abs(fa - self._fracAlly) > 0.0005
                   or abs(fe - self._fracEnemy) > 0.0005)
        self._fracAlly = fa
        self._fracEnemy = fe
        self._pushTFTexts()
        if changed:
            self.restyleBars()
        try:
            if self._allyText is not None:
                self._allyText.text = self._fmt(ally)
            if self._enemyText is not None:
                self._enemyText.text = self._fmt(enemy)
            # Periodically re-restyle: the game resets native bar styles
            # via as_updateViewSetting. Re-apply every ~10 refreshes.
            self._restyleCount += 1
            if self._restyleCount <= 30 or self._restyleCount % 10 == 0:
                self.restyleBars()
        except Exception:
            logerr('native top bar update failed:\n%s' % traceback.format_exc())

    def destroy(self):
        for comp in self._roots:
            try:
                GUI.delRoot(comp)
            except Exception:
                pass
        self._roots = []
        self._allyText = None
        self._enemyText = None
        self._fragbar = None
        self._allyBar = None
        self._enemyBar = None
        self._allyTF = None
        self._enemyTF = None
        self._created = False
        self._dumped = False


# ---------------------------------------------------------------- top plates

WHITE_TEX = 'gui/maps/krysys_white.dds'


class TopPlatesView(object):
    """Tournament-style team HP plates flanking the frag score (pure GUI)."""

    def __init__(self, configMgr):
        self.configMgr = configMgr
        self._roots = []
        self._allyText = None
        self._enemyText = None
        self._created = False

    @property
    def cfg(self):
        return self.configMgr.cfg.get('top', {})

    def _add(self, comp):
        GUI.addRoot(comp)
        self._roots.append(comp)
        return comp

    def _plate(self, cx, cy, cw, ch, colour, depth):
        w = GUI.Window(WHITE_TEX)
        try:
            w.materialFX = 'BLEND_COLOUR'
        except Exception:
            w.materialFX = 'BLEND'
        w.colour = tuple(colour)
        w.horizontalAnchor = 'CENTER'
        w.verticalAnchor = 'CENTER'
        w.position = (cx, cy, depth)
        w.size = (cw, ch)
        w.visible = True
        return self._add(w)

    def _text(self, cx, cy, font, colour, depth):
        t = GUI.Text('')
        t.font = font
        t.colour = tuple(colour)
        t.horizontalAnchor = 'CENTER'
        t.verticalAnchor = 'CENTER'
        t.position = (cx, cy, depth)
        t.materialFX = 'BLEND'
        t.visible = True
        return self._add(t)

    def create(self):
        if self._created or not self.cfg.get('enable', True):
            return
        try:
            width, height = GUI.screenResolution()
            width = float(width)
            height = float(height)
            cfg = self.cfg
            yPx = float(cfg.get('topYPx', 16))
            xOff = float(cfg.get('topXOffsetPx', 215))
            cy = 1.0 - 2.0 * yPx / height
            xAlly = -2.0 * xOff / width
            xEnemy = 2.0 * xOff / width
            font = cfg.get('font', 'default_big.font')
            self._allyText = self._text(xAlly, cy, font, cfg.get('allyTextColor', [255, 255, 255, 255]), 0.5)
            self._allyText.horizontalAnchor = 'RIGHT'
            self._enemyText = self._text(xEnemy, cy, font, cfg.get('enemyTextColor', [255, 255, 255, 255]), 0.5)
            self._enemyText.horizontalAnchor = 'LEFT'
            self._created = True
            log('top numbers created')
        except Exception:
            logerr('top numbers create failed:\n%s' % traceback.format_exc())
            self.destroy()

    def destroy(self):
        for comp in self._roots:
            try:
                GUI.delRoot(comp)
            except Exception:
                pass
        self._roots = []
        self._allyText = None
        self._enemyText = None
        self._created = False

    @staticmethod
    def _fmt(value):
        try:
            return '{:,}'.format(int(value)).replace(',', ' ')
        except Exception:
            return str(value)

    def update(self, ally, enemy):
        if not self._created:
            return
        try:
            if self._allyText is not None:
                self._allyText.text = self._fmt(ally)
            if self._enemyText is not None:
                self._enemyText.text = self._fmt(enemy)
        except Exception:
            logerr('top plates update failed:\n%s' % traceback.format_exc())


class TopBarView(object):
    """Own tournament top bar: dark translucent wings flanking the native
    score panel, team HP sums at the outer ends (pure BigWorld GUI, colors
    baked into DDS textures - no runtime tinting involved)."""

    def __init__(self, configMgr):
        self.configMgr = configMgr
        self._roots = []
        self._allyText = None
        self._enemyText = None
        self._allyBars = []
        self._enemyBars = []
        self._scrW = 1920.0
        self._scrH = 1080.0
        self._barFullPx = 282.0
        self._barHPx = 48.0
        self._gapPx = 56.0
        self._cy = 0.95
        self._created = False

    @property
    def cfg(self):
        return self.configMgr.cfg.get('topbar', {})

    def _test_battery(self, width, height):
        variants = [
            ('default', 'gui/maps/krysys_dark.dds', None, None),
            ('BLEND', 'gui/maps/krysys_dark.dds', 'BLEND', (255, 255, 255, 255)),
            ('SOLID', 'gui/maps/krysys_dark.dds', 'SOLID', (255, 255, 255, 255)),
            ('BLEND', 'system/maps/shadow.dds', 'BLEND', (255, 255, 255, 255)),
            ('SOLID', 'system/maps/shadow.dds', 'SOLID', (255, 255, 255, 255)),
            ('BLEND', 'gui/maps/krysys_white.dds', 'BLEND', (68, 114, 196, 255)),
            ('BLEND_COLOUR', 'gui/maps/krysys_white.dds', 'BLEND_COLOUR', (68, 114, 196, 255)),
            ('SOLID', 'gui/maps/krysys_white.dds', 'SOLID', (68, 114, 196, 255)),
        ]
        yPx = 300.0
        cy = 1.0 - 2.0 * yPx / height
        cyLabel = 1.0 - 2.0 * (yPx - 45.0) / height
        step = 110.0
        x0 = -step * (len(variants) - 1) / 2.0
        for i, (mfxName, tex, mfx, tint) in enumerate(variants):
            xPx = x0 + i * step
            cx = 2.0 * xPx / width
            label = '%d' % (i + 1)
            try:
                w = GUI.Window(tex)
                if mfx is not None:
                    w.materialFX = mfx
                if tint is not None:
                    w.colour = tint
                w.horizontalAnchor = 'CENTER'
                w.verticalAnchor = 'CENTER'
                w.position = (cx, cy, 0.5)
                w.size = (2.0 * 100.0 / width, 2.0 * 50.0 / height)
                w.visible = True
                self._add(w)
                log('test %s: window ok (%s %s tint=%s)' % (label, tex, mfxName, tint))
            except Exception as e:
                log('test %s: FAILED %r (%s %s)' % (label, e, tex, mfxName))
            t = self._mktext(cx, cyLabel, 'default_medium.font', [255, 255, 0, 255], 'CENTER')
            t.text = label

    def _add(self, comp):
        GUI.addRoot(comp)
        self._roots.append(comp)
        return comp

    @staticmethod
    def _mkcomp(tex):
        # GUI.Text рисуется непрозрачно, а GUI.Window - всегда ~50%:
        # пробуем базовый GUI.Simple, при его отсутствии откатываемся на Window
        try:
            return GUI.Simple(tex), 'Simple'
        except Exception:
            return GUI.Window(tex), 'Window'

    def _mktext(self, cx, cy, font, colour, hAnchor, depth=0.3):
        t = GUI.Text('')
        t.font = font
        t.colour = tuple(colour)
        t.horizontalAnchor = hAnchor
        t.verticalAnchor = 'CENTER'
        t.position = (cx, cy, depth)
        t.materialFX = 'BLEND'
        t.visible = True
        return self._add(t)

    def create(self):
        if self._created or not self.cfg.get('enable', True):
            return
        try:
            width, height = GUI.screenResolution()
            width = float(width)
            height = float(height)
            cfg = self.cfg
            yPx = float(cfg.get('yPx', 22))
            gap = float(cfg.get('centerGapPx', 56))
            bw = float(cfg.get('barWidthPx', 282))
            bh = float(cfg.get('barHeightPx', 24))
            pad = float(cfg.get('basePadPx', 5))
            inset = float(cfg.get('sumInsetPx', 38))
            allyTex = cfg.get('allyTexture', 'gui/maps/krysys_ally.dds')
            enemyTex = cfg.get('enemyTexture', 'gui/maps/krysys_enemy.dds')
            baseTex = cfg.get('baseTexture', 'gui/maps/krysys_dark.dds')
            font = cfg.get('font', 'default_big.font')
            tcol = cfg.get('textColor', [255, 255, 255, 255])
            cy = 1.0 - 2.0 * yPx / height

            mfx = cfg.get('plateMaterialFX', 'SOLID')
            layers = max(1, int(cfg.get('opacityLayers', 3)))

            def mkwin(tex, cxPx, wPx, hPx, depth):
                for i in range(layers):
                    w, kind = self._mkcomp(tex)
                    w.materialFX = mfx
                    w.colour = (255, 255, 255, 255)
                    w.horizontalAnchor = 'CENTER'
                    w.verticalAnchor = 'CENTER'
                    w.position = (2.0 * cxPx / width, cy, depth - i * 0.01)
                    w.size = (2.0 * wPx / width, 2.0 * hPx / height)
                    w.visible = True
                    self._add(w)

            if cfg.get('centerBaseEnable', True):
                # серая подложка ПОД счётом (между плитами), без рамок вокруг плит
                cbh = float(cfg.get('centerBaseHeightPx', 30))
                mkwin(baseTex, 0.0, 2.0 * gap, cbh, 0.7)

            if cfg.get('trackEnable', True):
                # статичные тёмные треки ПОД полосами: полная ширина, не тают
                trackTex = cfg.get('trackTexture', 'gui/maps/krysys_track.dds')
                mkwin(trackTex, -(gap + bw / 2.0), bw, bh, 0.7)
                mkwin(trackTex, (gap + bw / 2.0), bw, bh, 0.7)

            # полосы ХП: якорь на ВНУТРЕННЕМ крае (у счёта), тают от внешнего
            # края к центру пропорционально ХП команды
            self._scrW = width
            self._scrH = height
            self._barFullPx = bw
            self._barHPx = bh
            self._allyBars = []
            self._enemyBars = []

            compKind = ['?']
            self._gapPx = gap
            self._cy = cy

            def mkbar(tex, side, depth):
                store = self._allyBars if side < 0 else self._enemyBars
                for i in range(layers):
                    w, kind = self._mkcomp(tex)
                    compKind[0] = kind
                    w.materialFX = mfx
                    w.colour = (255, 255, 255, 255)
                    w.verticalAnchor = 'CENTER'
                    # LEFT/RIGHT якоря движок игнорирует: позиция всегда ЦЕНТР
                    # квада - позицию видимой части считаем сами (и в update)
                    w.horizontalAnchor = 'CENTER'
                    w.position = (2.0 * (side * (gap + bw / 2.0)) / width, cy, depth - i * 0.01)
                    w.size = (2.0 * bw / width, 2.0 * bh / height)
                    w.visible = True
                    self._add(w)
                    store.append(w)

            mkbar(allyTex, -1, 0.6)
            mkbar(enemyTex, 1, 0.6)
            log('topbar bars component=%s' % compKind[0])

            xa = -(gap + bw - inset)
            xe = (gap + bw - inset)
            self._allyText = self._mktext(2.0 * xa / width, cy, font, tcol, 'LEFT')
            self._enemyText = self._mktext(2.0 * xe / width, cy, font, tcol, 'RIGHT')

            names = cfg.get('teamNames', {})
            if names.get('enable', False):
                nfont = names.get('font', 'default_medium.font')
                ninset = float(names.get('insetPx', 14))
                xna = -(gap + ninset)
                xne = (gap + ninset)
                na = self._mktext(2.0 * xna / width, cy, nfont, names.get('allyColor', [235, 240, 255, 255]), 'RIGHT')
                na.text = names.get('ally', '')
                ne = self._mktext(2.0 * xne / width, cy, nfont, names.get('enemyColor', [255, 235, 235, 255]), 'LEFT')
                ne.text = names.get('enemy', '')

            self._created = True
            log('tournament top bar created (gap=%s bw=%s bh=%s)' % (gap, bw, bh))
        except Exception:
            logerr('top bar create failed:\n%s' % traceback.format_exc())
            self.destroy()

    def destroy(self):
        for comp in self._roots:
            try:
                GUI.delRoot(comp)
            except Exception:
                pass
        self._roots = []
        self._allyText = None
        self._enemyText = None
        self._allyBars = []
        self._enemyBars = []
        self._created = False

    @staticmethod
    def _fmt(value):
        try:
            return '{:,}'.format(int(value)).replace(',', ' ')
        except Exception:
            return str(value)

    def update(self, ally, enemy, allyMax=0, enemyMax=0):
        if not self._created:
            return
        try:
            if self._allyText is not None:
                self._allyText.text = self._fmt(ally)
            if self._enemyText is not None:
                self._enemyText.text = self._fmt(enemy)
            if self._allyBars or self._enemyBars:
                sh = 2.0 * self._barHPx / self._scrH
                fa = min(1.0, float(ally) / allyMax) if allyMax else 1.0
                fe = min(1.0, float(enemy) / enemyMax) if enemyMax else 1.0
                waPx = self._barFullPx * max(0.0, fa)
                wePx = self._barFullPx * max(0.0, fe)
                wa = 2.0 * waPx / self._scrW
                we = 2.0 * wePx / self._scrW
                xa = -2.0 * (self._gapPx + waPx / 2.0) / self._scrW
                xe = 2.0 * (self._gapPx + wePx / 2.0) / self._scrW
                for w in self._allyBars:
                    w.size = (wa, sh)
                    p = w.position
                    w.position = (xa, self._cy, p[2])
                for w in self._enemyBars:
                    w.size = (we, sh)
                    p = w.position
                    w.position = (xe, self._cy, p[2])
        except Exception:
            logerr('top bar update failed:\n%s' % traceback.format_exc())


# ---------------------------------------------------------------- controller

class Controller(object):

    def __init__(self):
        self.inBattle = False
        self._altState = False
        self.topPlates = TopPlatesView(g_configMgr)
        self.topBar = TopBarView(g_configMgr)
        self.nativeTopBar = NativeTopBarView(g_configMgr)
        g_tracker.updated += self.refresh
        ServicesLocator.appLoader.onGUISpaceEntered += self.onGUISpaceEntered
        ServicesLocator.appLoader.onGUISpaceLeft += self.onGUISpaceLeft
        g_eventBus.addListener(GameEvent.SHOW_EXTENDED_INFO, self._handleShowExtendedInfo, scope=EVENT_BUS_SCOPE.BATTLE)

    def onGUISpaceEntered(self, spaceID):
        if spaceID != GuiGlobalSpaceID.BATTLE:
            return
        if not g_configMgr.cfg.get('enable', True):
            return
        self.inBattle = True
        g_events.onBattleLoaded()
        BigWorld.callback(0.5, self._battleStart)

    def _lowerCapturePanel(self):
        """Капчур-панель (Захват базы...) перекрывала ромбы - опускаем ниже.
        Модуля team_bases_panel в Lesta нет (ImportError) - достаём компонент
        через battle page по alias 'teamBasesPanel'."""
        try:
            natCfg = g_configMgr.cfg.get('nativebar', {})
            if not (g_configMgr.cfg.get('enable', True)
                    and natCfg.get('enable', True)):
                return
            off = float(natCfg.get('captureOffsetYPx', 32))
            if not off:
                return
            app = ServicesLocator.appLoader.getApp(APP_NAME_SPACE.SF_BATTLE)
            if app is None:
                return
            page = None
            # в Lesta нет gui.Scaleform.framework.ViewTypes (ImportError в бою
            # 31.07) - контейнер достаём по WindowLayer из frameworks.wulf
            for layer in (WindowLayer.VIEW, getattr(WindowLayer, 'SUB_VIEW', WindowLayer.VIEW)):
                try:
                    container = app.containerManager.getContainer(layer)
                    if container is not None:
                        page = container.getView()
                except Exception:
                    page = None
                if page is not None:
                    break
            comp = None
            if page is not None and hasattr(page, 'getComponent'):
                comp = page.getComponent('teamBasesPanel')
            fo = getattr(comp, 'flashObject', None) if comp is not None else None
            if fo is not None:
                fo.y = float(fo.y) + off
                log('capture panel (teamBasesPanel) moved down by %s' % off)
            else:
                log('capture panel not found: page=%s comp=%s'
                    % (page is not None, comp is not None))
        except Exception:
            logerr('capture panel move failed:\n%s' % traceback.format_exc())

    def _battleStart(self):
        if not self.inBattle:
            return
        try:
            g_tracker.start()
            nb = g_configMgr.cfg.get('nativebar', {})
            ally_col = nb.get('barColorAlly', [68, 114, 196, 255])
            enemy_col = nb.get('barColorEnemy', [185, 66, 66, 255])
            _recolor_ear_swf(ally_col, enemy_col)
            app = ServicesLocator.appLoader.getApp(APP_NAME_SPACE.SF_BATTLE)
            if app:
                if g_configMgr.cfg.get('ears', {}).get('enable', True):
                    app.loadView(SFViewLoadParams(EARS_INJECTOR))
                if g_configMgr.cfg.get('team', {}).get('enable', False):
                    app.loadView(SFViewLoadParams(TEAM_INJECTOR))
            if g_configMgr.cfg.get('top', {}).get('enable', False):
                self.topPlates.create()
            BigWorld.callback(4.0, self._lowerCapturePanel)
            natEnable = g_configMgr.cfg.get('nativebar', {}).get('enable', True)
            if g_configMgr.cfg.get('topbar', {}).get('enable', False) and not natEnable:
                self.topBar.create()
            if natEnable:
                self.nativeTopBar.create()
            self.refresh()
        except Exception:
            logerr('battle start failed:\n%s' % traceback.format_exc())

    def onGUISpaceLeft(self, spaceID):
        if spaceID != GuiGlobalSpaceID.BATTLE:
            return
        self.inBattle = False
        try:
            g_tracker.stop()
            g_events.onBattleClosed()
            self.topPlates.destroy()
            self.topBar.destroy()
            self.nativeTopBar.destroy()
            g_configMgr.save()
        except Exception:
            logerr('battle close failed:\n%s' % traceback.format_exc())

    def onEarsViewReady(self):
        log('ears flash view ready')
        self.refresh()

    def onTeamViewReady(self):
        log('team flash view ready')
        self.refresh()

    def _handleShowExtendedInfo(self, event):
        state = event.ctx['isDown']
        if state != self._altState:
            self._altState = state
            g_events.onAlternateState(state)

    # --- data builders ---

    def refresh(self):
        if not self.inBattle or not g_tracker.started:
            return
        try:
            self._pushEars()
            self._pushTeam()
            ally, enemy = 0, 0
            allyMax, enemyMax = 0, 0
            for veh in g_tracker.vehicles.values():
                hp = veh['health'] if veh['alive'] else 0
                mx = max(0, veh['maxHealth'])
                if veh['team'] == g_tracker.playerTeam:
                    ally += max(0, hp)
                    allyMax += mx
                else:
                    enemy += max(0, hp)
                    enemyMax += mx

            self.topPlates.update(ally, enemy)
            self.topBar.update(ally, enemy, allyMax, enemyMax)
            self.nativeTopBar.update(ally, enemy, allyMax, enemyMax)
        except Exception:
            logerr('refresh failed:\n%s' % traceback.format_exc())

    def _pushEars(self):
        cfg = g_configMgr.cfg.get('ears', {})
        data = {}
        for vid, veh in g_tracker.vehicles.items():
            isRight = veh['team'] != g_tracker.playerTeam
            sideCfg = cfg.get('right' if isRight else 'left', {})
            labelTpl = sideCfg.get('label', {}).get('text', '')
            hp = veh['health'] if veh['alive'] else 0
            percent = 0
            if hp > 0 and veh['maxHealth']:
                percent = max(0, min(100, int(hp * 100 / veh['maxHealth'])))
            label = labelTpl.replace('{{hp_current}}', str(hp))
            label = label.replace('{{hp_max}}', str(veh['maxHealth']))
            label = label.replace('{{hp_percent}}', str(percent))
            data[vid] = {'isRight': isRight,
               'currentHealth': hp,
               'percent': percent,
               'label': label}

        g_events.updateEarsData(data)

    def _pushTeam(self):
        hp = {'ally': {'current': 0, 'max': 0}, 'enemy': {'current': 0, 'max': 0}}
        ctx = {'ally': {'frags': 0, 'hp_percent': 0, 'hp_value': 0},
           'enemy': {'frags': 0, 'hp_percent': 0, 'hp_value': 0},
           'hp_diff': '0'}
        for vid, veh in g_tracker.vehicles.items():
            side = 'ally' if veh['team'] == g_tracker.playerTeam else 'enemy'
            cur = veh['health'] if veh['alive'] else 0
            hp[side]['current'] += max(0, cur)
            hp[side]['max'] += max(0, veh['maxHealth'])
            if not veh['alive']:
                # dead ally = frag for enemy team and vice versa
                other = 'enemy' if side == 'ally' else 'ally'
                ctx[other]['frags'] += 1

        for side in ('ally', 'enemy'):
            ctx[side]['hp_value'] = int(hp[side]['current'])
            ctx[side]['hp_percent'] = int(hp[side]['current'] * 100.0 / hp[side]['max']) if hp[side]['max'] else 0

        diff = int(hp['ally']['current']) - int(hp['enemy']['current'])
        prefix = '+' if diff > 0 else ''
        ctx['hp_diff'] = prefix + str(diff)
        hp['hp_diff'] = ctx['hp_diff']
        player = {'penetrations': 0, 'damage': {'all': 0, 'team': 0, 'average': 0, 'latest': 0}}
        g_events.updateTeamData(hp, player, ctx)


# ---------------------------------------------------------------- wiring

# Write recolored ear SWF to res_mods at boot (overrides .mtmod-bundled
# default for next launch).  Clean up old hash-named files from prior versions.
_cleanup_old_ear_swfs()
try:
    _nb_boot = g_configMgr.cfg.get('nativebar', {})
    _ally_boot = _nb_boot.get('barColorAlly', [68, 114, 196, 255])
    _enemy_boot = _nb_boot.get('barColorEnemy', [185, 66, 66, 255])
    _recolor_ear_swf(_ally_boot, _enemy_boot)
except Exception:
    logerr('boot ear SWF write failed:\n%s' % traceback.format_exc())

# EARS_INJECTOR uses fixed name 'krysys_ears.swf' — bundled in .mtmod
# (default colors, visible to Scaleform VFS immediately) and overridden
# by res_mods (config colors, after restart).
g_entitiesFactories.addSettings(ViewSettings(EARS_INJECTOR, View, EARS_SWF_NAME, WindowLayer.WINDOW, None, ScopeTemplates.DEFAULT_SCOPE))
g_entitiesFactories.addSettings(ViewSettings(EARS_VIEW, PlayersHealthUI, None, WindowLayer.UNDEFINED, None, ScopeTemplates.DEFAULT_SCOPE))
g_entitiesFactories.addSettings(ViewSettings(TEAM_INJECTOR, TeamHealthBattleInjector, 'TeamHealth.swf', WindowLayer.WINDOW, None, ScopeTemplates.GLOBAL_SCOPE))
g_entitiesFactories.addSettings(ViewSettings(TEAM_VIEW, TeamHealthBattleView, None, WindowLayer.UNDEFINED, None, ScopeTemplates.DEFAULT_SCOPE))

g_controller = Controller()


# hide the native score-panel HP bar to avoid duplication with TeamHealth
try:
    from gui.Scaleform.daapi.view.battle.shared.frag_correlation_bar import FragCorrelationBar, _FragBarViewState

    @override(FragCorrelationBar, '_populate')
    def _hooked_fragbar_populate(baseMethod, baseObject, *a, **kw):
        result = baseMethod(baseObject, *a, **kw)

        state = {'diamondsMoved': False, 'scoreMoved': False, 'fragDumped': False,
                 'supremacyMoved': False}

        # supremacy arrow element names: ally=greenBackground, enemy=red/purpleBackground
        SUPREMACY_NAMES = ('greenBackground', 'redBackground', 'purpleBackground')

        def _colorTransform(obj, rgba):
            """Tint a Flash display object via transform.colorTransform."""
            try:
                r, g, b, a = rgba
                tr = obj.transform
                ct = tr.colorTransform
                ct.redMultiplier = 0.0
                ct.greenMultiplier = 0.0
                ct.blueMultiplier = 0.0
                ct.alphaMultiplier = 1.0
                ct.redOffset = float(r)
                ct.greenOffset = float(g)
                ct.blueOffset = float(b)
                ct.alphaOffset = 0.0
                tr.colorTransform = ct
                return True
            except Exception:
                return False

        def _adjust():
            try:
                fo = baseObject.flashObject
                if fo is None:
                    return
                natCfg = g_configMgr.cfg.get('nativebar', {})
                tbCfg = g_configMgr.cfg.get('topbar', {})
                natEnable = (g_configMgr.cfg.get('enable', True)
                             and natCfg.get('enable', True))
                tbEnable = (g_configMgr.cfg.get('enable', True)
                            and tbCfg.get('enable', False))
                # diamonds offset: nativebar or topbar can request it
                diaOffset = 0.0
                if natEnable:
                    diaOffset = float(natCfg.get('diamondsOffsetYPx', 39))
                elif tbEnable:
                    diaOffset = float(tbCfg.get('diamondsOffsetYPx', 26))
                # hide native HP strips only when topbar (GUI plates) is active
                # AND nativebar is NOT active (nativebar keeps them visible);
                # nativebar takes priority over topbar
                hideStrips = (tbEnable and not natEnable
                              and tbCfg.get('hideNativeHpStrips', True))
                # supremacy arrows offset: center on bars
                supOff = float(natCfg.get('supremacyOffsetYPx', 6)) if natEnable else 0.0
                supColorEnable = natCfg.get('supremacyColorEnable', True) if natEnable else False
                allyCol = natCfg.get('barColorAlly', [68, 114, 196, 255])
                enemyCol = natCfg.get('barColorEnemy', [185, 66, 66, 255])
                # ONE-TIME dump of ALL fragbar children for diagnostics
                if not state['fragDumped']:
                    state['fragDumped'] = True
                    try:
                        fn = int(fo.numChildren)
                        for fi in range(fn):
                            try:
                                fc = fo.getChildAt(fi)
                                log('fragbar child[%d] name=%r x=%s y=%s w=%s h=%s vis=%s numChildren=%s'
                                    % (fi, str(fc.name), getattr(fc, 'x', '?'),
                                       getattr(fc, 'y', '?'), getattr(fc, 'width', '?'),
                                       getattr(fc, 'height', '?'), getattr(fc, 'visible', '?'),
                                       getattr(fc, 'numChildren', '?')))
                            except Exception:
                                pass
                    except Exception:
                        pass
                # Process supremacy arrows: move + color + raise z-order
                if not state['supremacyMoved']:
                    supArrows = []
                    try:
                        n_sup = int(fo.numChildren)
                        for si in range(n_sup):
                            try:
                                sc = fo.getChildAt(si)
                                sn = str(sc.name)
                            except Exception:
                                continue
                            if sn in SUPREMACY_NAMES:
                                supArrows.append(sc)
                    except Exception:
                        pass
                    if supArrows and (supOff or supColorEnable):
                        state['supremacyMoved'] = True
                        for arrow in supArrows:
                            an = str(arrow.name)
                            try:
                                if supOff:
                                    arrow.y = float(arrow.y) + supOff
                                    log('fragbar supremacy %s moved down by %s' % (an, supOff))
                                if supColorEnable:
                                    # ally arrows (greenBackground) on left (x<0)
                                    # enemy arrows (red/purpleBackground) on right (x>0)
                                    isAlly = float(arrow.x) < 0
                                    col = allyCol if isAlly else enemyCol
                                    if _colorTransform(arrow, col):
                                        log('fragbar supremacy %s tinted to %s' % (an, col[:3]))
                                    else:
                                        log('fragbar supremacy %s tint FAILED' % an)
                                # raise z-order: move to top (last child = front)
                                try:
                                    fo.setChildIndex(arrow, int(fo.numChildren) - 1)
                                    log('fragbar supremacy %s raised to top z-order' % an)
                                except Exception as e:
                                    log('fragbar supremacy %s z-order failed: %r' % (an, e))
                            except Exception:
                                pass
                n = int(fo.numChildren)
                for i in range(n):
                    try:
                        ch = fo.getChildAt(i)
                        name = str(ch.name)
                    except Exception:
                        continue
                    # diamonds: instanceNN container
                    if name.startswith('instance'):
                        g_controller.nativeTopBar._knownInstances.add(name)
                    if diaOffset and name.startswith('instance') and not state['diamondsMoved']:
                        ch.y = float(ch.y) + diaOffset
                        state['diamondsMoved'] = True
                        log('fragbar diamonds (%s) moved down by %s' % (name, diaOffset))
                    # счёт: опустить к центру полос
                    scoreOff = 0.0
                    if natEnable:
                        scoreOff = float(natCfg.get('scoreOffsetYPx', 8))
                    # bg — это ТЁМНЫЙ ФОН (затемнение), НЕ бейдж преимущества.
                    # Оставляем bg на месте (не двигаем).
                    if (scoreOff and not state['scoreMoved']
                            and name in ('allyTeamFragsField',
                                         'enemyTeamFragsField',
                                         'teamFragsSeparatorField')):
                        try:
                            ch.y = float(ch.y) + scoreOff
                            if name == 'teamFragsSeparatorField':
                                state['scoreMoved'] = True
                                log('fragbar score fields moved down by %s' % scoreOff)
                        except Exception:
                            pass
                    # опорная точка выравнивания: поле счёта
                    if name == 'allyTeamFragsField':
                        try:
                            g_controller.nativeTopBar._scoreCenterY = (
                                float(ch.y) + float(ch.height) / 2.0)
                        except Exception:
                            pass
                    # native HP bars
                    if name in ('allyTeamHealthBar', 'enemyTeamHealthBar'):
                        if hideStrips:
                            was = ch.visible
                            ch.visible = False
                            if was:
                                log('fragbar native hp strip %r hidden (topbar mode)' % name)
                        elif natEnable:
                            # capture for nativebar restyle
                            if name == 'allyTeamHealthBar':
                                g_controller.nativeTopBar._allyBar = ch
                            else:
                                g_controller.nativeTopBar._enemyBar = ch
                            g_controller.nativeTopBar._fragbar = fo
                            log('fragbar native hp strip %r captured (nativebar mode)' % name)
                # restyle captured bars
                if natEnable:
                    g_controller.nativeTopBar.restyleBars()
                # re-raise supremacy arrows AFTER restyleBars (which draws on
                # bar containers via graphics, changing display list order)
                if state['supremacyMoved']:
                    try:
                        nn = int(fo.numChildren)
                        for ri in range(nn):
                            try:
                                rc = fo.getChildAt(ri)
                                rn = str(rc.name)
                            except Exception:
                                continue
                            if rn in SUPREMACY_NAMES:
                                try:
                                    fo.setChildIndex(rc, int(fo.numChildren) - 1)
                                except Exception:
                                    pass
                    except Exception:
                        pass
            except Exception:
                logerr('fragbar adjust failed:\n%s' % traceback.format_exc())

        _adjust()  # сразу: полосы уже могут существовать
        for _d in (0.2, 0.5, 1.0, 2.0, 4.0, 7.0, 10.0):
            BigWorld.callback(_d, _adjust)
        return result

    @override(FragCorrelationBar, '_FragCorrelationBar__changeSetting')
    def _hooked_changeSetting(baseMethod, baseObject, mask, newValue, flag):
        natEnable = (g_configMgr.cfg.get('enable', True)
                     and g_configMgr.cfg.get('nativebar', {}).get('enable', True))
        tbEnable = (g_configMgr.cfg.get('topbar', {}).get('enable', False))
        anyTopbar = (g_configMgr.cfg.get('team', {}).get('enable', False)
                     or g_configMgr.cfg.get('top', {}).get('enable', False)
                     or tbEnable)
        if g_configMgr.cfg.get('enable', True) and anyTopbar:
            # In nativebar mode we WANT the native HP bar visible, so only
            # suppress it for the old topbar (GUI plates) mode
            if flag == _FragBarViewState.SHOW_HP_BAR and not natEnable:
                newValue = False
            elif flag == _FragBarViewState.SHOW_HP_BAR and natEnable:
                newValue = True  # force-show the native opaque bar
            if (flag == getattr(_FragBarViewState, 'SHOW_VEHICLES_COUNTER', 8)
                    and tbEnable
                    and g_configMgr.cfg.get('topbar', {}).get('hideNativeDiamonds', False)):
                newValue = False
        return baseMethod(baseObject, mask, newValue, flag)
except ImportError:
    logerr('frag_correlation_bar import failed:\n%s' % traceback.format_exc())


@override(Vehicle, 'onHealthChanged')
def _hooked_onHealthChanged(baseMethod, baseObject, newHealth, oldHealth, attackerID, attackReasonID, *a, **kw):
    result = baseMethod(baseObject, newHealth, oldHealth, attackerID, attackReasonID, *a, **kw)
    try:
        g_tracker.onHealthChanged(baseObject.id, newHealth)
    except Exception:
        logerr('onHealthChanged hook failed:\n%s' % traceback.format_exc())
    return result


@override(Vehicle, '_Vehicle__onVehicleDeath')
def _hooked_onVehicleDeath(baseMethod, baseObject, *a, **kw):
    result = baseMethod(baseObject, *a, **kw)
    try:
        g_tracker.onVehicleDeath(baseObject.id)
    except Exception:
        logerr('onVehicleDeath hook failed:\n%s' % traceback.format_exc())
    return result


@override(Vehicle, '_Vehicle__onAppearanceReady')
def _hooked_onAppearanceReady(baseMethod, baseObject, *a, **kw):
    result = baseMethod(baseObject, *a, **kw)
    try:
        g_tracker.rebuild(baseObject.id)
    except Exception:
        logerr('onAppearanceReady hook failed:\n%s' % traceback.format_exc())
    return result



_initMSA()
log('ready, v%s' % __version__)




