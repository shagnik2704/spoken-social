import axios from 'axios'
import { useAuthStore } from '@/store/authStore'
import { useServiceStatusStore } from '@/store/serviceStatusStore'

const SERVICE_DOWN_STATUSES = new Set([502, 503, 504])

const api = axios.create({
    baseURL:import.meta.env.VITE_API_URL || '/',
})

api.interceptors.request.use((config)=>{
    const token = localStorage.getItem('token')
    if(token){
        config.headers.Authorization=`Bearer ${token}`
    }
    return config
})
api.interceptors.response.use(
    (response) => response,
    (error)=>{
        if(error.response?.status === 401){
            useAuthStore.getState().logout()
        }
        if ((!error.response && error.code !== 'ERR_CANCELED') || SERVICE_DOWN_STATUSES.has(error.response?.status)) {
            useServiceStatusStore.getState().reportTrouble()
        }
        return  Promise.reject(error)
    }
)



export default api
