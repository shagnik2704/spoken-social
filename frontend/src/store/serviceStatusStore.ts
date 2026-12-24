import { create } from 'zustand'

export type ServiceStatus = 'ok' | 'down' | 'offline'

const HEALTH_URL = `${import.meta.env.VITE_API_URL || ''}/api/health`
const HEALTH_TIMEOUT_MS = 8000

const isHealthy = async (): Promise<boolean> => {
    const controller = new AbortController()
    const timer = window.setTimeout(() => controller.abort(), HEALTH_TIMEOUT_MS)
    try {
        const res = await fetch(HEALTH_URL, { cache: 'no-store', signal: controller.signal })
        return res.ok
    } catch {
        return false
    } finally {
        window.clearTimeout(timer)
    }
}

interface ServiceStatusState {
    status: ServiceStatus
    isChecking: boolean
    check: () => Promise<boolean>
    reportTrouble: () => void
}

export const useServiceStatusStore = create<ServiceStatusState>((set, get) => ({
    status: 'ok',
    isChecking: false,

    check: async () => {
        if (get().isChecking) return get().status === 'ok'
        set({ isChecking: true })
        const healthy = navigator.onLine && (await isHealthy())
        set({ isChecking: false, status: healthy ? 'ok' : navigator.onLine ? 'down' : 'offline' })
        return healthy
    },

    reportTrouble: () => {
        if (get().status !== 'ok' || get().isChecking) return
        void get().check()
    },
}))
