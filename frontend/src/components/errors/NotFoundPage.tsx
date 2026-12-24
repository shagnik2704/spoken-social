import { Link, useNavigate } from 'react-router-dom'
import { ArrowLeft, LayoutDashboard } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useUserStore } from '@/store/userStore'
import { ErrorScreen } from './ErrorScreen'

const HOME_BY_ROLE: Record<string, string> = { admin: '/admin', coordinator: '/coordinator' }

const NotFoundPage: React.FC = () => {
    const navigate = useNavigate()
    const role = useUserStore(state => state.user?.role)
    const home = HOME_BY_ROLE[role ?? ''] ?? '/dashboard'
    const canGoBack = window.history.length > 1

    return (
        <ErrorScreen
            pose="lost"
            eyebrow="404 · Page not found"
            title="Echo can't find this page"
            actions={
                <>
                    <Button asChild size="lg" className="min-h-11 gap-1.5 cursor-pointer transition duration-200 ease-in-out">
                        <Link to={home}>
                            <LayoutDashboard className="size-4" />
                            Go to my dashboard
                        </Link>
                    </Button>
                    {canGoBack && (
                        <Button variant="outline" size="lg" onClick={() => navigate(-1)} className="min-h-11 gap-1.5 cursor-pointer transition duration-200 ease-in-out">
                            <ArrowLeft className="size-4" />
                            Go back
                        </Button>
                    )}
                </>
            }
        >
            <p>The link may be old, or the page may have moved. Your courses and progress are safe.</p>
        </ErrorScreen>
    )
}

export default NotFoundPage
