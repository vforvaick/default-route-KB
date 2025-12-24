import { useState } from 'react'

function SearchBar({ onSearch }) {
    const [query, setQuery] = useState('')
    const [isOpen, setIsOpen] = useState(false)

    const handleSubmit = (e) => {
        e.preventDefault()
        if (query.trim()) {
            onSearch(query)
            setQuery('')
            setIsOpen(false)
        }
    }

    return (
        <div className="relative">
            <button
                onClick={() => setIsOpen(!isOpen)}
                className="flex items-center gap-2 px-3 py-2 bg-dark-800 hover:bg-dark-700 border border-dark-700 rounded-lg text-dark-400 hover:text-dark-200 transition-colors"
            >
                <svg
                    xmlns="http://www.w3.org/2000/svg"
                    className="h-4 w-4"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                >
                    <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
                    />
                </svg>
                <span className="text-sm hidden sm:inline">Search</span>
                <kbd className="hidden md:inline-flex items-center gap-1 px-1.5 py-0.5 text-xs bg-dark-700 rounded">
                    ⌘K
                </kbd>
            </button>

            {isOpen && (
                <>
                    <div
                        className="fixed inset-0 bg-dark-950/60 backdrop-blur-sm z-40"
                        onClick={() => setIsOpen(false)}
                    />

                    <div className="fixed top-1/4 left-1/2 -translate-x-1/2 w-full max-w-lg z-50 animate-fade-in px-4">
                        <form
                            onSubmit={handleSubmit}
                            className="bg-dark-900 border border-dark-700 rounded-xl shadow-2xl overflow-hidden"
                        >
                            <div className="flex items-center gap-3 px-4 py-3 border-b border-dark-700">
                                <svg
                                    xmlns="http://www.w3.org/2000/svg"
                                    className="h-5 w-5 text-dark-400"
                                    fill="none"
                                    viewBox="0 0 24 24"
                                    stroke="currentColor"
                                >
                                    <path
                                        strokeLinecap="round"
                                        strokeLinejoin="round"
                                        strokeWidth={2}
                                        d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
                                    />
                                </svg>
                                <input
                                    type="text"
                                    value={query}
                                    onChange={(e) => setQuery(e.target.value)}
                                    placeholder="Search commands, troubleshooting guides..."
                                    className="flex-1 bg-transparent text-dark-100 placeholder-dark-500 focus:outline-none"
                                    autoFocus
                                />
                                <button
                                    type="button"
                                    onClick={() => setIsOpen(false)}
                                    className="text-xs text-dark-500 hover:text-dark-300"
                                >
                                    ESC
                                </button>
                            </div>
                            <div className="px-4 py-3 text-sm text-dark-400">
                                <p>💡 Try: "ospf neighbor", "bgp troubleshooting", "vlan config"</p>
                            </div>
                        </form>
                    </div>
                </>
            )}
        </div>
    )
}

export default SearchBar
