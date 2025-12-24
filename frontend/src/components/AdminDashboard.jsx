import { useState, useEffect } from 'react'

const API_BASE = '/api'

function AdminDashboard({ onClose }) {
    const [stats, setStats] = useState(null)
    const [flagged, setFlagged] = useState([])
    const [loading, setLoading] = useState(true)
    const [activeTab, setActiveTab] = useState('overview')
    const [webSearching, setWebSearching] = useState(null)

    useEffect(() => {
        fetchData()
    }, [])

    const fetchData = async () => {
        setLoading(true)
        try {
            const [statsRes, flaggedRes] = await Promise.all([
                fetch(`${API_BASE}/admin/stats`),
                fetch(`${API_BASE}/flagged?status=pending`)
            ])

            if (statsRes.ok) setStats(await statsRes.json())
            if (flaggedRes.ok) {
                const data = await flaggedRes.json()
                setFlagged(data.questions || [])
            }
        } catch (e) {
            console.error('Failed to fetch admin data:', e)
        } finally {
            setLoading(false)
        }
    }

    const handleWebSearch = async (questionId, question) => {
        setWebSearching(questionId)
        try {
            const res = await fetch(`${API_BASE}/web-search`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ question, flagged_id: questionId })
            })
            if (res.ok) {
                const data = await res.json()
                // Update flagged list with web result
                setFlagged(prev => prev.map(q =>
                    q.id === questionId
                        ? { ...q, web_search_result: JSON.stringify(data), status: 'web_searched' }
                        : q
                ))
            }
        } catch (e) {
            console.error('Web search failed:', e)
        } finally {
            setWebSearching(null)
        }
    }

    const handleApproval = async (questionId, action) => {
        try {
            await fetch(`${API_BASE}/flagged/${questionId}/approve`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ flagged_id: questionId, action })
            })
            // Remove from list
            setFlagged(prev => prev.filter(q => q.id !== questionId))
        } catch (e) {
            console.error('Approval failed:', e)
        }
    }

    if (loading) {
        return (
            <div className="fixed inset-0 bg-dark-950/80 backdrop-blur-sm flex items-center justify-center z-50">
                <div className="bg-dark-900 rounded-2xl p-8 text-dark-100">
                    <div className="animate-spin w-8 h-8 border-2 border-primary-500 border-t-transparent rounded-full mx-auto"></div>
                    <p className="mt-4">Loading admin data...</p>
                </div>
            </div>
        )
    }

    return (
        <div className="fixed inset-0 bg-dark-950/80 backdrop-blur-sm flex items-center justify-center z-50 p-4">
            <div className="bg-dark-900 rounded-2xl w-full max-w-4xl max-h-[90vh] overflow-hidden flex flex-col border border-dark-700">
                {/* Header */}
                <div className="p-4 border-b border-dark-700 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-amber-500 to-orange-600 flex items-center justify-center">
                            <span className="text-xl">⚙️</span>
                        </div>
                        <div>
                            <h2 className="text-xl font-bold text-dark-50">Admin Dashboard</h2>
                            <p className="text-xs text-dark-400">Manage KB health & flagged questions</p>
                        </div>
                    </div>
                    <button onClick={onClose} className="p-2 hover:bg-dark-800 rounded-lg text-dark-400 hover:text-dark-100">
                        ✕
                    </button>
                </div>

                {/* Tabs */}
                <div className="flex border-b border-dark-700">
                    {['overview', 'flagged'].map(tab => (
                        <button
                            key={tab}
                            onClick={() => setActiveTab(tab)}
                            className={`px-6 py-3 text-sm font-medium transition-colors ${activeTab === tab
                                    ? 'text-primary-400 border-b-2 border-primary-400'
                                    : 'text-dark-400 hover:text-dark-200'
                                }`}
                        >
                            {tab === 'overview' ? '📊 Overview' : `🚩 Flagged (${flagged.length})`}
                        </button>
                    ))}
                </div>

                {/* Content */}
                <div className="flex-1 overflow-y-auto p-6">
                    {activeTab === 'overview' && stats && (
                        <div className="space-y-6">
                            {/* Stats Cards */}
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                <div className="bg-dark-800 rounded-xl p-4 border border-dark-700">
                                    <p className="text-dark-400 text-sm">Total Entries</p>
                                    <p className="text-3xl font-bold text-primary-400">{stats.entries?.total || 0}</p>
                                </div>
                                <div className="bg-dark-800 rounded-xl p-4 border border-dark-700">
                                    <p className="text-dark-400 text-sm">Stale Entries</p>
                                    <p className="text-3xl font-bold text-amber-400">{stats.entries?.stale || 0}</p>
                                    <p className="text-xs text-dark-500">Not verified in 6+ months</p>
                                </div>
                                <div className="bg-dark-800 rounded-xl p-4 border border-dark-700">
                                    <p className="text-dark-400 text-sm">Pending Questions</p>
                                    <p className="text-3xl font-bold text-rose-400">{stats.flagged?.pending || 0}</p>
                                </div>
                            </div>

                            {/* Entries by Category */}
                            <div className="bg-dark-800 rounded-xl p-4 border border-dark-700">
                                <h3 className="text-lg font-semibold text-dark-100 mb-4">Entries by Category</h3>
                                <div className="space-y-2">
                                    {stats.entries?.by_category?.map((cat, i) => (
                                        <div key={i} className="flex items-center justify-between py-2 border-b border-dark-700 last:border-0">
                                            <div className="flex items-center gap-2">
                                                <span className="px-2 py-1 bg-primary-500/20 text-primary-300 rounded text-xs">
                                                    {cat.vendor || 'unknown'}
                                                </span>
                                                <span className="text-dark-200">{cat.category || 'uncategorized'}</span>
                                            </div>
                                            <span className="text-dark-400">{cat.total} entries</span>
                                        </div>
                                    ))}
                                </div>
                            </div>

                            {/* Web Search Status */}
                            <div className="bg-dark-800 rounded-xl p-4 border border-dark-700">
                                <div className="flex items-center gap-2">
                                    <span className={`w-3 h-3 rounded-full ${stats.web_search_available ? 'bg-green-500' : 'bg-red-500'}`}></span>
                                    <span className="text-dark-200">
                                        Web Search: {stats.web_search_available ? 'Available' : 'Not Configured'}
                                    </span>
                                </div>
                            </div>
                        </div>
                    )}

                    {activeTab === 'flagged' && (
                        <div className="space-y-4">
                            {flagged.length === 0 ? (
                                <div className="text-center py-12 text-dark-400">
                                    <p className="text-4xl mb-2">🎉</p>
                                    <p>No pending questions!</p>
                                </div>
                            ) : (
                                flagged.map(q => (
                                    <div key={q.id} className="bg-dark-800 rounded-xl p-4 border border-dark-700">
                                        <div className="flex items-start justify-between gap-4">
                                            <div className="flex-1">
                                                <p className="text-dark-100 font-medium">{q.question}</p>
                                                <div className="flex items-center gap-4 mt-2 text-xs text-dark-400">
                                                    <span>Asked {q.asked_count}x</span>
                                                    <span>First: {new Date(q.first_asked_at).toLocaleDateString()}</span>
                                                    <span className={`px-2 py-0.5 rounded ${q.status === 'pending' ? 'bg-amber-500/20 text-amber-300' :
                                                            q.status === 'web_searched' ? 'bg-blue-500/20 text-blue-300' :
                                                                'bg-dark-700 text-dark-300'
                                                        }`}>
                                                        {q.status}
                                                    </span>
                                                </div>
                                            </div>
                                            <div className="flex gap-2">
                                                {!q.web_search_result && (
                                                    <button
                                                        onClick={() => handleWebSearch(q.id, q.question)}
                                                        disabled={webSearching === q.id}
                                                        className="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white text-sm rounded-lg disabled:opacity-50"
                                                    >
                                                        {webSearching === q.id ? '...' : '🔍 Search'}
                                                    </button>
                                                )}
                                                <button
                                                    onClick={() => handleApproval(q.id, 'reject')}
                                                    className="px-3 py-1.5 bg-dark-700 hover:bg-dark-600 text-dark-300 text-sm rounded-lg"
                                                >
                                                    ✕ Reject
                                                </button>
                                            </div>
                                        </div>

                                        {q.web_search_result && (
                                            <div className="mt-3 p-3 bg-dark-900 rounded-lg text-sm">
                                                <p className="text-dark-400 mb-2">Web Search Results:</p>
                                                <pre className="text-dark-300 text-xs overflow-x-auto whitespace-pre-wrap">
                                                    {typeof q.web_search_result === 'string'
                                                        ? JSON.parse(q.web_search_result).answer?.slice(0, 500) + '...'
                                                        : 'No results'
                                                    }
                                                </pre>
                                            </div>
                                        )}
                                    </div>
                                ))
                            )}
                        </div>
                    )}
                </div>
            </div>
        </div>
    )
}

export default AdminDashboard
