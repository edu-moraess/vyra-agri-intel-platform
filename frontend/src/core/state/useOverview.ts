import { useEffect, useState } from 'react'
import type { OverviewPayload } from '../contracts/api'
import { getOverview } from '../api/overview'

interface OverviewState {
  data: OverviewPayload | null
  error: string
  loading: boolean
}

export function useOverview(): OverviewState {
  const [data, setData] = useState<OverviewPayload | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 15000)

    getOverview(controller.signal)
      .then(result => {
        setData(result)
        setError('')
      })
      .catch(reason => {
        if (reason?.name === 'AbortError') {
          setError('Tempo limite excedido ao carregar os artefatos.')
        } else {
          setError(reason?.message || 'Falha ao carregar dados operacionais.')
        }
      })
      .finally(() => {
        window.clearTimeout(timeout)
        if (!controller.signal.aborted) setLoading(false)
      })

    return () => {
      window.clearTimeout(timeout)
      controller.abort()
    }
  }, [])

  return { data, error, loading }
}
