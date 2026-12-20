# -*- coding: utf-8 -*-
"""تنبيهات تظهر مرة واحدة على الشاشة الرئيسية:
- نسخة أحدث من نجد موجودة في مستودع نجد (مرة في اليوم على الأكثر).
- لا يوجد أي مفتاح لمواقع الترجمة (مرة واحدة فقط): شرح سريع لمفتاح SubDL المجاني."""
import os
import re
import time

import xbmc
import xbmcgui

from .common import ADDON, ADDON_NAME, PROFILE, http, log, setting, cache_get, cache_put

ADDONS_XML = 'https://raw.githubusercontent.com/akj3nn/najd-kodi-repo/main/repo/addons.xml'
ADDON_ID = 'service.subtitles.najdsmart'


def _ver(v):
    return tuple(int(x) for x in re.findall(r'\d+', v or ''))


def installed():
    return ADDON.getAddonInfo('version')


def latest():
    """آخر نسخة في مستودع نجد (تُقرأ مرة كل 12 ساعة). '' إذا تعذر."""
    c = cache_get('latest_version.txt', 12 * 3600)
    if c:
        return c.decode('utf-8').strip()
    try:
        raw = http(ADDONS_XML, raw=True, timeout=15, retries=0).decode('utf-8', 'replace')
    except Exception as e:
        log('version check failed: %s' % e)
        return ''
    m = re.search(r'id="%s"[^>]*?version="([^"]+)"' % re.escape(ADDON_ID), raw, re.S)
    v = m.group(1) if m else ''
    if v:
        cache_put('latest_version.txt', v)
    return v


def outdated():
    """(النسخة المثبتة، الأحدث) إذا كانت المثبتة أقدم، وإلا None."""
    cur, new = installed(), latest()
    if new and _ver(new) > _ver(cur):
        return cur, new
    return None


def has_site_key():
    return any((setting(k) or '').strip() for k in ('subdl_key', 'subsource_key', 'os_key'))


def _quiet():
    return xbmc.getCondVisibility('Window.IsActive(home)') and \
        not xbmc.getCondVisibility('Player.HasMedia') and \
        not xbmc.getCondVisibility('System.HasActiveModalDialog')


def run(monitor, first_run=False):
    """يعمل في خيط عند بدء الخدمة: ينتظر لحظة هادئة على الشاشة الرئيسية ثم ينبّه."""
    if monitor.waitForAbort(60):
        return
    for _ in range(300):                # حتى 25 دقيقة تقريباً
        if _quiet():
            break
        if monitor.waitForAbort(5):
            return
    else:
        return
    try:
        old = outdated()
    except Exception as e:
        old = None
        log('version check: %s' % e)
    if old:
        flag = 'update_told_%s.txt' % old[1]
        if not cache_get(flag, 86400):          # مرة في اليوم على الأكثر لكل نسخة
            cache_put(flag, str(time.time()))
            log('a newer version is out: %s (installed %s)' % (old[1], old[0]))
            xbmcgui.Dialog().notification(
                ADDON_NAME, 'نسخة جديدة متاحة: %s — حدّث من «مستودع نجد»' % old[1],
                os.path.join(ADDON.getAddonInfo('path'), 'icon.png'), 10000)
            if monitor.waitForAbort(12):
                return
    if first_run or has_site_key():
        return
    flag = os.path.join(PROFILE, 'no_site_key_told')
    if os.path.exists(flag):
        return
    try:
        with open(flag, 'w') as f:
            f.write(str(time.time()))
    except OSError:
        pass
    xbmcgui.Dialog().ok(
        ADDON_NAME,
        'لا يوجد أي مفتاح لمواقع الترجمة، لذلك يبحث نجد في فهرسه وإضافات الترجمة الأخرى فقط.[CR]'
        'أضف مفتاح [B]SubDL[/B] المجاني (أكثر موقع فيه ترجمات عربية):[CR]'
        '1) سجّل في [B]subdl.com[/B] ثم افتح صفحة الحساب وانسخ مفتاح API.[CR]'
        '2) إعدادات نجد ← مواقع الترجمة ← مفتاح SubDL، أو «أدخل المفاتيح من الجوال».')
