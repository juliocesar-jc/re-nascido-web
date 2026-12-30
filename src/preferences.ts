'use client'

import { useSyncExternalStore } from 'react'

/** Choices of the site panel. They live in this device only, for the current tab. */
export interface Preferences { sound: boolean; motion: boolean; quality: 'auto' | 'light' | 'full' }

const DEFAULTS: Preferences = { sound: false, motion: true, quality: 'auto' }
const KEY = 're-nascido'
let current = DEFAULTS
let loaded = false
const listeners = new Set<() => void>()

function read() {
  if (loaded || typeof window === 'undefined') return current
  loaded = true
  try {
    const v = JSON.parse(sessionStorage.getItem(KEY) ?? '{}')
    // sound never starts by itself: browsers block it, and nobody wants it
    current = { ...DEFAULTS, motion: v.motion !== false, quality: v.quality === 'light' || v.quality === 'full' ? v.quality : 'auto' }
  } catch { /* private mode: keep the defaults */ }
  return current
}

export function setPreferences(p: Partial<Preferences>) {
  current = { ...read(), ...p }
  try { sessionStorage.setItem(KEY, JSON.stringify(current)) } catch { /* same */ }
  document.documentElement.dataset.motion = current.motion ? 'on' : 'paused'
  listeners.forEach((f) => f())
}

export const usePreferences = () =>
  useSyncExternalStore((f) => { listeners.add(f); return () => { listeners.delete(f) } }, read, () => DEFAULTS)
