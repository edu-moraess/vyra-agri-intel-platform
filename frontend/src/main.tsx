
import React from 'react'
import { createRoot } from 'react-dom/client'
import App from './App'
import './style.css'

class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { hasError: boolean; message: string }
> {
  constructor(props: any) {
    super(props)
    this.state = { hasError: false, message: '' }
  }
  static getDerivedStateFromError(error: Error) {
    return { hasError: true, message: error.message }
  }
  render() {
    if (this.state.hasError) {
      return <div style={{padding:32,color:'#e8edf5',background:'#09111c',minHeight:'100vh'}}>
        <h2>VYRA interface error</h2>
        <p>{this.state.message}</p>
        <p>Reload the page after checking the service logs.</p>
      </div>
    }
    return this.props.children
  }
}

createRoot(document.getElementById('root')!).render(
  <ErrorBoundary><App /></ErrorBoundary>
)
