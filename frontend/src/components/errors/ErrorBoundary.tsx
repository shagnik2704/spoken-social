import { Component, type ErrorInfo, type ReactNode } from 'react'
import { Home, RotateCw } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { ErrorScreen } from './ErrorScreen'

interface ErrorBoundaryProps {
    children: ReactNode
    resetKey?: string
    fullScreen?: boolean
}

interface ErrorBoundaryState {
    error: Error | null
    errorKey?: string
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
    state: ErrorBoundaryState = { error: null }

    static getDerivedStateFromError(error: Error): Partial<ErrorBoundaryState> {
        return { error }
    }

    static getDerivedStateFromProps(props: ErrorBoundaryProps, state: ErrorBoundaryState): Partial<ErrorBoundaryState> | null {
        if (state.error && state.errorKey !== undefined && props.resetKey !== state.errorKey) return { error: null, errorKey: undefined }
        if (state.error && state.errorKey === undefined) return { errorKey: props.resetKey }
        return null
    }

    componentDidCatch(error: Error, info: ErrorInfo): void {
        console.error('Page crashed:', error, info.componentStack)
    }

    render(): ReactNode {
        if (!this.state.error) return this.props.children
        return (
            <ErrorScreen
                pose="tangled"
                eyebrow="Something went wrong"
                title="Echo got tangled up"
                fullScreen={this.props.fullScreen}
                actions={
                    <>
                        <Button size="lg" onClick={() => window.location.reload()} className="min-h-11 gap-1.5 cursor-pointer transition duration-200 ease-in-out">
                            <RotateCw className="size-4" />
                            Try again
                        </Button>
                        <Button variant="outline" size="lg" onClick={() => window.location.assign('/')} className="min-h-11 gap-1.5 cursor-pointer transition duration-200 ease-in-out">
                            <Home className="size-4" />
                            Go to my courses
                        </Button>
                    </>
                }
            >
                <p>This page hit a problem while loading. Your work is saved. Try again, and if it keeps happening, tell us at support@edupyramids.org.</p>
            </ErrorScreen>
        )
    }
}
