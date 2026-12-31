'use client'

import { createContext, useContext, type ReactNode } from 'react'
import { VERSION } from '@/project'
import type { Release } from '@/release'

const Ctx = createContext<Release>(VERSION)
/** The published version, for the parts that run in the browser. The layout reads it on the server. */
export const useRelease = () => useContext(Ctx)
export const ReleaseProvider = ({ release, children }: { release: Release; children: ReactNode }) => <Ctx value={release}>{children}</Ctx>
