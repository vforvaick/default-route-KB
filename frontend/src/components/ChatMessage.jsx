import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism'

function ChatMessage({ message }) {
  const { role, content, sources, flagged, streaming, modelUsed } = message
  const isUser = role === 'user'

  const copyToClipboard = (code) => {
    navigator.clipboard.writeText(code)
  }

  return (
    <div
      className={`flex animate-fade-in ${isUser ? 'justify-end' : 'justify-start'}`}
    >
      <div
        className={`max-w-[85%] ${isUser ? 'chat-user' : 'chat-assistant'
          }`}
      >
        {isUser ? (
          <p className="whitespace-pre-wrap">{content}</p>
        ) : (
          <div className="markdown-content">
            <ReactMarkdown
              components={{
                code({ node, inline, className, children, ...props }) {
                  const match = /language-(\w+)/.exec(className || '')
                  const codeString = String(children).replace(/\n$/, '')

                  if (!inline && match) {
                    return (
                      <div className="relative group my-3">
                        <div className="absolute right-2 top-2 opacity-0 group-hover:opacity-100 transition-opacity">
                          <button
                            onClick={() => copyToClipboard(codeString)}
                            className="px-2 py-1 text-xs bg-dark-700 hover:bg-dark-600 rounded text-dark-300 hover:text-dark-100 transition-colors"
                          >
                            Copy
                          </button>
                        </div>
                        <SyntaxHighlighter
                          style={oneDark}
                          language={match[1]}
                          PreTag="div"
                          customStyle={{
                            margin: 0,
                            borderRadius: '0.5rem',
                            fontSize: '0.875rem',
                          }}
                          {...props}
                        >
                          {codeString}
                        </SyntaxHighlighter>
                      </div>
                    )
                  }

                  return (
                    <code
                      className="bg-dark-700 px-1.5 py-0.5 rounded text-primary-300 text-sm"
                      {...props}
                    >
                      {children}
                    </code>
                  )
                },
              }}
            >
              {content}
            </ReactMarkdown>

            {/* Streaming cursor */}
            {streaming && (
              <span className="inline-block w-2 h-5 bg-primary-400 animate-pulse ml-1" />
            )}

            {/* Sources */}
            {sources && sources.length > 0 && (
              <div className="mt-4 pt-3 border-t border-dark-700">
                <p className="text-xs text-dark-400 mb-2">📚 Sources:</p>
                <div className="flex flex-wrap gap-2">
                  {sources.map((src, i) => (
                    <span
                      key={i}
                      className="text-xs bg-dark-700 px-2 py-1 rounded-full text-primary-300"
                    >
                      {src}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* Model indicator */}
            {modelUsed && !streaming && (
              <div className="mt-3 flex items-center gap-2">
                <span className="text-xs text-dark-500 flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full bg-green-500"></span>
                  {modelUsed}
                </span>
              </div>
            )}

            {/* Flagged indicator */}
            {flagged && (
              <div className="mt-3 p-2 bg-amber-500/10 border border-amber-500/30 rounded-lg text-amber-300 text-sm">
                ⚠️ This question has been flagged for review and knowledge base expansion.
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

export default ChatMessage

