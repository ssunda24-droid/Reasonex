// If the page breaks, show a message instead of a blank screen.
import { Component } from 'react'

export default class ErrorBoundary extends Component {
  state = { broken: false }

  static getDerivedStateFromError() {
    return { broken: true }
  }

  render() {
    if (!this.state.broken) return this.props.children
    return (
      <main>
        <p className="error" role="alert">
          Something went wrong on this page. Please refresh it.
        </p>
      </main>
    )
  }
}
