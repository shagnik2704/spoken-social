import { useEffect, useRef } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { RotateCw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useAuthStore } from '@/store/authStore'
import { useServiceStatusStore } from '@/store/serviceStatusStore'
import { useUserStore } from '@/store/userStore'
import { ErrorScreen } from './ErrorScreen'

const RECHECK_INTERVAL_MS = 10000

export const ServiceStatusOverlay: React.FC = () => {
    const status = useServiceStatusStore(state => state.status)
    const isChecking = useServiceStatusStore(state => state.isChecking)
    const check = useServiceStatusStore(state => state.check)
    const reportTrouble = useServiceStatusStore(state => state.reportTrouble)
    const queryClient = useQueryClient()
    const wasDown = useRef(false)

    useEffect(() => {
        window.addEventListener('offline', reportTrouble)
        return () => window.removeEventListener('offline', reportTrouble)
    }, [reportTrouble])

    useEffect(() => {
        if (status === 'ok') {
            if (wasDown.current) {
                wasDown.current = false
                void queryClient.invalidateQueries()
                if (useAuthStore.getState().isAuthenticated && !useUserStore.getState().user) void useUserStore.getState().fetchUser()
            }
            return
        }
        wasDown.current = true
        const recheck = (): void => void check()
        const timer = window.setInterval(recheck, RECHECK_INTERVAL_MS)
        window.addEventListener('online', recheck)
        return () => {
            window.clearInterval(timer)
            window.removeEventListener('online', recheck)
        }
    }, [status, check, queryClient])

    if (status === 'ok') return null

    const isOffline = status === 'offline'
    return (
        <div role="alertdialog" aria-modal="true" aria-labelledby="service-status-title" className="fixed inset-0 z-[100] overflow-y-auto bg-background">
            <ErrorScreen
                pose={isOffline ? 'offline' : 'repair'}
                eyebrow={isOffline ? 'No connection' : '503 · Back soon'}
                title={isOffline ? "You're offline" : 'Echo is fixing things'}
                titleId="service-status-title"
                fullScreen
                actions={
                    <Button size="lg" onClick={() => void check()} disabled={isChecking} className="min-h-11 gap-1.5 cursor-pointer transition duration-200 ease-in-out">
                        <RotateCw className={isChecking ? 'size-4 animate-spin motion-reduce:animate-none' : 'size-4'} />
                        {isChecking ? 'Checking…' : 'Try now'}
                    </Button>
                }
            >
                <p>
                    {isOffline
                        ? 'Check your Wi-Fi or mobile data.'
                        : "Spoken Social is down for a moment, usually for an update. It's normally back within a few minutes."}{' '}
                    Your work is saved, and this page reconnects on its own.
                </p>
            </ErrorScreen>
        </div>
    )
}
