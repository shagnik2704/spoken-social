import type React from 'react'
import { toast } from 'sonner'
import api from '@/lib/axios'

export const FORUMS_ORIGIN = 'https://forums.spoken-tutorial.org'

export interface LaunchForumOptions {
    newTab?: boolean
}

/** Extract a safe relative path+query on Forums from a full URL or relative target. */
export function extractForumNext(targetUrl?: string | null): string {
    if (!targetUrl) return '/'
    const trimmed = targetUrl.trim()
    if (!trimmed) return '/'

    if (trimmed.startsWith('/') && !trimmed.startsWith('//')) {
        return trimmed
    }

    try {
        const parsed = new URL(trimmed)
        if (parsed.hostname === 'forums.spoken-tutorial.org') {
            const path = parsed.pathname || '/'
            return `${path}${parsed.search}`
        }
    } catch {
        // Invalid URL; fall back to root
    }

    return '/'
}

function buildDirectForumFallback(targetUrl?: string | null): string {
    if (targetUrl) {
        try {
            const parsed = new URL(targetUrl)
            if (parsed.hostname === 'forums.spoken-tutorial.org') {
                return targetUrl
            }
        } catch {
            // Fall through to relative normalization
        }
    }
    return `${FORUMS_ORIGIN}${extractForumNext(targetUrl)}`
}

/**
 * Redirect the authenticated user to Spoken Tutorial Forums via a short-lived
 * signed JWT handoff so they are logged in automatically.
 */
export async function launchForumWithSso(
    targetUrl?: string | null,
    options: LaunchForumOptions = {},
): Promise<void> {
    const newTab = options.newTab ?? true
    const next = extractForumNext(targetUrl)
    const returnTo = `${window.location.pathname}${window.location.search}`
    const fallbackUrl = buildDirectForumFallback(targetUrl)

    // Open the tab synchronously inside the click gesture to avoid popup blockers.
    const popup = newTab ? window.open('', '_blank') : null
    if (popup) {
        popup.opener = null
    }

    try {
        const { data } = await api.post<{ redirectUrl: string }>('/api/auth/forum-sso', {
            next,
            return_to: returnTo,
        })
        const destination = data.redirectUrl
        if (newTab) {
            if (popup && !popup.closed) {
                popup.location.href = destination
            } else {
                window.location.href = destination
            }
        } else {
            window.location.href = destination
        }
    } catch (error: unknown) {
        const status = (error as { response?: { status?: number; data?: { detail?: string } } })?.response?.status
        if (status === 403) {
            if (popup && !popup.closed) {
                popup.close()
            }
            toast.error('Exit impersonation mode before opening Forums.')
            return
        }

        console.warn('Forum SSO handoff failed; falling back to direct Forums URL', error)
        if (newTab) {
            if (popup && !popup.closed) {
                popup.location.href = fallbackUrl
            } else {
                window.location.href = fallbackUrl
            }
        } else {
            window.location.href = fallbackUrl
        }
    }
}

export function handleForumLinkClick(
    targetUrl?: string | null,
    options: LaunchForumOptions = {},
): React.MouseEventHandler<HTMLAnchorElement> {
    return (event) => {
        // Allow modifier-click / middle-click to use the native anchor href if desired,
        // and intercept normal left clicks so the SSO handoff runs.
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) {
            return
        }
        event.preventDefault()
        void launchForumWithSso(targetUrl, options)
    }
}
