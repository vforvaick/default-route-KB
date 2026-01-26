import { useState, useRef, useEffect } from 'react'
import ChatMessage from './components/ChatMessage'
import SearchBar from './components/SearchBar'
import AdminDashboard from './components/AdminDashboard'

const API_BASE = '/api'

function App() {
    const [messages, setMessages] = useState([
        {
            role: 'assistant',
            content: `# Welcome to NetEng KB 👋

I'm your Network Engineering knowledge assistant. I can help you find:

- **Cisco & Juniper commands** - Quick syntax lookup
- **F5 BIG-IP & BIG-IQ** - Load balancing, iRules, management
- **Infoblox DNS/DHCP** - WAPI commands, IPAM, troubleshooting
- **Troubleshooting guides** - Step-by-step procedures  
- **Best practices** - Network design patterns

Try asking me something like:
- "show ospf neighbor commands"
- "F5 virtual server configuration"
- "Infoblox create DNS record"
- "how to troubleshoot BGP flapping"

*Your knowledge base has been indexed and ready to search!*`,
            sources: [],
        },
    ])
    const [input, setInput] = useState('')
    const [loading, setLoading] = useState(false)
    const [showAdmin, setShowAdmin] = useState(false)
    const messagesEndRef = useRef(null)
    const inputRef = useRef(null)

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
    }

    useEffect(() => {
        scrollToBottom()
    }, [messages])

    useEffect(() => {
        inputRef.current?.focus()
    }, [])

    const handleSubmit = async (e) => {
        e.preventDefault()
        if (!input.trim() || loading) return

        const userMessage = input.trim()
        setInput('')
        setMessages((prev) => [...prev, { role: 'user', content: userMessage }])
        setLoading(true)

        // Add placeholder for streaming response
        const assistantMsgIndex = messages.length + 1
        setMessages((prev) => [
            ...prev,
            { role: 'assistant', content: '', sources: [], streaming: true },
        ])

        try {
            const response = await fetch(`${API_BASE}/chat/stream`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: userMessage }),
            })

            if (!response.ok) {
                // Fallback to non-streaming
                const fallbackResponse = await fetch(`${API_BASE}/chat`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ message: userMessage }),
                })
                const data = await fallbackResponse.json()
                setMessages((prev) => {
                    const updated = [...prev]
                    updated[assistantMsgIndex] = {
                        role: 'assistant',
                        content: data.response,
                        sources: data.sources || [],
                        flagged: data.flagged,
                        modelUsed: data.model_used,
                    }
                    return updated
                })
                return
            }

            // Stream SSE response
            const reader = response.body.getReader()
            const decoder = new TextDecoder()
            let fullContent = ''

            while (true) {
                const { done, value } = await reader.read()
                if (done) break

                const chunk = decoder.decode(value)
                const lines = chunk.split('\n')

                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        const data = line.slice(6)
                        if (data === '[DONE]') continue
                        if (data.startsWith('[ERROR]')) {
                            fullContent += `\n\n⚠️ ${data}`
                            continue
                        }
                        fullContent += data

                        // Update message in real-time
                        setMessages((prev) => {
                            const updated = [...prev]
                            updated[assistantMsgIndex] = {
                                role: 'assistant',
                                content: fullContent,
                                sources: [],
                                streaming: true,
                            }
                            return updated
                        })
                    }
                }
            }

            // Finalize streaming message
            setMessages((prev) => {
                const updated = [...prev]
                updated[assistantMsgIndex] = {
                    role: 'assistant',
                    content: fullContent || 'No response received.',
                    sources: [],
                    streaming: false,
                    modelUsed: 'gemini-2.0-flash-exp',
                }
                return updated
            })
        } catch (error) {
            console.error('Chat error:', error)
            setMessages((prev) => {
                const updated = [...prev]
                updated[assistantMsgIndex] = {
                    role: 'assistant',
                    content: '⚠️ Sorry, there was an error processing your request. Please make sure the backend server is running.',
                    sources: [],
                    streaming: false,
                }
                return updated
            })
        } finally {
            setLoading(false)
        }
    }

    const handleSearch = async (query) => {
        if (!query.trim()) return

        try {
            const response = await fetch(`${API_BASE}/search?q=${encodeURIComponent(query)}`)
            if (!response.ok) throw new Error('Search failed')

            const data = await response.json()

            if (data.results.length === 0) {
                setMessages((prev) => [
                    ...prev,
                    { role: 'user', content: `🔍 Search: ${query}` },
                    { role: 'assistant', content: 'No results found for your search.', sources: [] },
                ])
            } else {
                const resultContent = data.results
                    .map((r) => `### ${r.title}\n\`${r.file_path}\`\n\n${r.snippet || ''}`)
                    .join('\n\n---\n\n')

                setMessages((prev) => [
                    ...prev,
                    { role: 'user', content: `🔍 Search: ${query}` },
                    {
                        role: 'assistant',
                        content: `Found **${data.total}** results:\n\n${resultContent}`,
                        sources: data.results.map((r) => r.file_path),
                    },
                ])
            }
        } catch (error) {
            console.error('Search error:', error)
        }
    }

    return (
        <div className="min-h-screen bg-gradient-to-br from-dark-950 via-dark-900 to-dark-950 flex flex-col">
            {/* Header */}
            <header className="border-b border-dark-800 bg-dark-900/80 backdrop-blur-sm sticky top-0 z-10">
                <div className="max-w-4xl mx-auto px-4 py-4 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-500 to-primary-700 flex items-center justify-center">
                            <span className="text-xl">🔌</span>
                        </div>
                        <div>
                            <h1 className="text-xl font-bold text-dark-50">NetEng KB</h1>
                            <p className="text-xs text-dark-400">Network Knowledge Base</p>
                        </div>
                    </div>
                    <div className="flex items-center gap-2">
                        <SearchBar onSearch={handleSearch} />
                        <button
                            onClick={() => setShowAdmin(true)}
                            className="p-2 hover:bg-dark-800 rounded-lg text-dark-400 hover:text-primary-400 transition-colors"
                            title="Admin Dashboard"
                        >
                            ⚙️
                        </button>
                    </div>
                </div>
            </header>

            {/* Messages */}
            <main className="flex-1 overflow-y-auto">
                <div className="max-w-4xl mx-auto px-4 py-6 space-y-4">
                    {messages.map((msg, i) => (
                        <ChatMessage key={i} message={msg} />
                    ))}
                    {loading && (
                        <div className="flex items-center gap-2 text-dark-400 animate-pulse">
                            <div className="w-2 h-2 rounded-full bg-primary-500 animate-bounce" />
                            <div className="w-2 h-2 rounded-full bg-primary-500 animate-bounce" style={{ animationDelay: '0.1s' }} />
                            <div className="w-2 h-2 rounded-full bg-primary-500 animate-bounce" style={{ animationDelay: '0.2s' }} />
                            <span className="ml-2">Searching knowledge base...</span>
                        </div>
                    )}
                    <div ref={messagesEndRef} />
                </div>
            </main>

            {/* Input */}
            <footer className="border-t border-dark-800 bg-dark-900/80 backdrop-blur-sm sticky bottom-0">
                <form onSubmit={handleSubmit} className="max-w-4xl mx-auto px-4 py-4">
                    <div className="flex gap-3">
                        <input
                            ref={inputRef}
                            type="text"
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            placeholder="Ask about Cisco, Juniper commands or troubleshooting..."
                            className="flex-1 bg-dark-800 border border-dark-700 rounded-xl px-4 py-3 text-dark-100 placeholder-dark-500 focus:outline-none focus:border-primary-500 focus:ring-1 focus:ring-primary-500 transition-all"
                            disabled={loading}
                        />
                        <button
                            type="submit"
                            disabled={loading || !input.trim()}
                            className="px-6 py-3 bg-gradient-to-r from-primary-600 to-primary-500 hover:from-primary-500 hover:to-primary-400 text-white font-medium rounded-xl transition-all disabled:opacity-50 disabled:cursor-not-allowed shadow-lg shadow-primary-500/20"
                        >
                            Send
                        </button>
                    </div>
                    <p className="text-xs text-dark-500 mt-2 text-center">
                        Powered by SQLite FTS5 + Gemini AI • Local-first knowledge management
                    </p>
                </form>
            </footer>

            {/* Admin Dashboard Modal */}
            {showAdmin && <AdminDashboard onClose={() => setShowAdmin(false)} />}
        </div>
    )
}

export default App
