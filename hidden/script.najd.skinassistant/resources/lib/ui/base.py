# -*- coding: utf-8 -*-
"""Rows and views shared by every screen of the window."""
import time

GOOD, WARN, BAD, DIM, GOLD = 'FF5CCB8A', 'FFE9B949', 'FFE5484D', 'FF8CA9B8', 'FFE9B949'


def when(ts):
    return time.strftime('%Y-%m-%d %H:%M', time.localtime(ts)) if ts else '—'


class Row(object):
    def __init__(self, label, label2='', desc='', icon='', color='', click=None, menu=None, kind='item'):
        self.label = label
        self.label2 = label2
        self.desc = desc
        self.icon = icon
        self.color = color
        self.click = click
        self.menu = menu
        self.kind = kind          # 'action' | 'item' | 'info' | 'header'


def action(label, click, desc='', label2='', icon='g_play.png'):
    return Row(label, label2, desc, icon, GOLD, click, kind='action')


def info(label, label2='', desc='', color=DIM, icon='g_info.png'):
    return Row(label, label2, desc, icon, color, kind='info')


def header(label):
    return Row(label, kind='header')


class View(object):
    title = ''
    hint = ''

    def __init__(self, c):
        self.c = c
        self.ctx = c.ctx
        self.d = c.d

    def rows(self):
        return []

    def leave(self):
        """Called on Back. Return False to stay in this view."""
        return True
