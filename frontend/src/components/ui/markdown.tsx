import React from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import remarkBreaks from 'remark-breaks'
import rehypeHighlight from 'rehype-highlight'
import rehypeRaw from 'rehype-raw'
import { CopyButton } from './copy-button'
import { cn } from '@/lib/utils'

// Import highlight.js styles - using a theme that works well with both light and dark modes
import 'highlight.js/styles/atom-one-dark.css'

interface MarkdownProps {
  content: string
  className?: string
}

export function Markdown({ content, className }: MarkdownProps) {
  return (
    <div className={cn('chat-markdown overflow-hidden', className)}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkBreaks]}
        rehypePlugins={[rehypeHighlight, rehypeRaw]}
        components={{
          // Custom code block styling with syntax highlighting
          code({ node, inline, className, children, ...props }) {
            const match = /language-(\w+)/.exec(className || '')
            const codeContent = String(children).replace(/\n$/, '')
            
            return !inline && match ? (
              <div className="relative group my-4">
                <pre className="bg-slate-900 text-slate-100 rounded-md p-4 overflow-x-auto border text-sm max-w-full">
                  <code className={className} {...props}>
                    {children}
                  </code>
                </pre>
                <div className="absolute top-2 right-2 flex items-center gap-2">
                  {match[1] && (
                    <div className="text-xs text-slate-400 bg-slate-800 px-2 py-1 rounded">
                      {match[1]}
                    </div>
                  )}
                  <div className="opacity-0 group-hover:opacity-100 transition-opacity">
                    <CopyButton text={codeContent} />
                  </div>
                </div>
              </div>
            ) : (
              <code 
                className="bg-muted px-1.5 py-0.5 rounded text-sm font-mono border break-all" 
                {...props}
              >
                {children}
              </code>
            )
          },
          // Custom table styling with responsive wrapper
          table({ children }) {
            return (
              <div className="overflow-x-auto my-4 max-w-full">
                <table className="min-w-full border-collapse border border-border rounded-md">
                  {children}
                </table>
              </div>
            )
          },
          th({ children }) {
            return (
              <th className="border border-border bg-muted px-3 py-2 text-left font-medium text-sm">
                {children}
              </th>
            )
          },
          td({ children }) {
            return (
              <td className="border border-border px-3 py-2 text-sm">
                {children}
              </td>
            )
          },
          // Custom blockquote styling
          blockquote({ children }) {
            return (
              <blockquote className="border-l-4 border-primary pl-4 py-2 my-4 italic text-muted-foreground bg-muted/30 rounded-r">
                {children}
              </blockquote>
            )
          },
          // Custom list styling
          ul({ children }) {
            return <ul className="list-disc list-inside space-y-1 my-2 ml-2">{children}</ul>
          },
          ol({ children }) {
            return <ol className="list-decimal list-inside space-y-1 my-2 ml-2">{children}</ol>
          },
          // Custom link styling
          a({ href, children }) {
            return (
              <a 
                href={href} 
                target="_blank" 
                rel="noopener noreferrer"
                className="text-primary hover:underline font-medium"
              >
                {children}
              </a>
            )
          },
          // Custom heading styling - smaller for chat context
          h1({ children }) {
            return <h1 className="text-lg font-bold mb-2 mt-4 first:mt-0">{children}</h1>
          },
          h2({ children }) {
            return <h2 className="text-base font-semibold mb-2 mt-3 first:mt-0">{children}</h2>
          },
          h3({ children }) {
            return <h3 className="text-sm font-medium mb-1 mt-2 first:mt-0">{children}</h3>
          },
          h4({ children }) {
            return <h4 className="text-sm font-medium mb-1 mt-2 first:mt-0">{children}</h4>
          },
          // Custom paragraph styling
          p({ children }) {
            return <p className="mb-2 leading-relaxed first:mt-0 last:mb-0">{children}</p>
          },
          // Custom horizontal rule
          hr() {
            return <hr className="my-4 border-border" />
          }
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  )
}

// Lightweight markdown for inline content (no block elements)
export function InlineMarkdown({ content, className }: MarkdownProps) {
  return (
    <span className={cn('prose-sm inline', className)}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          p: ({ children }) => <span>{children}</span>,
          code: ({ children }) => (
            <code className="bg-muted px-1 py-0.5 rounded text-sm font-mono">
              {children}
            </code>
          ),
          strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
          em: ({ children }) => <em className="italic">{children}</em>,
          a: ({ href, children }) => (
            <a 
              href={href} 
              target="_blank" 
              rel="noopener noreferrer"
              className="text-primary hover:underline"
            >
              {children}
            </a>
          )
        }}
      >
        {content}
      </ReactMarkdown>
    </span>
  )
}