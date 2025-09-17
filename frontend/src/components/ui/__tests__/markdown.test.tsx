import { render, screen } from '@testing-library/react'
import { Markdown, InlineMarkdown } from '../markdown'

describe('Markdown', () => {
  it('renders basic markdown content', () => {
    const content = '# Hello World\n\nThis is a **bold** text with *italic* and `code`.'
    render(<Markdown content={content} />)
    
    expect(screen.getByText('Hello World')).toBeInTheDocument()
    expect(screen.getByText('bold')).toBeInTheDocument()
    expect(screen.getByText('italic')).toBeInTheDocument()
    expect(screen.getByText('code')).toBeInTheDocument()
  })

  it('renders code blocks with language detection', () => {
    const content = '```javascript\nconst hello = "world";\nconsole.log(hello);\n```'
    render(<Markdown content={content} />)
    
    expect(screen.getByText('javascript')).toBeInTheDocument()
    expect(screen.getByText('const')).toBeInTheDocument()
    expect(screen.getByText('"world"')).toBeInTheDocument()
  })

  it('renders tables correctly', () => {
    const content = `
| Name | Age |
|------|-----|
| John | 25  |
| Jane | 30  |
`
    render(<Markdown content={content} />)
    
    expect(screen.getByText('Name')).toBeInTheDocument()
    expect(screen.getByText('Age')).toBeInTheDocument()
    expect(screen.getByText('John')).toBeInTheDocument()
    expect(screen.getByText('Jane')).toBeInTheDocument()
  })

  it('renders lists correctly', () => {
    const content = `
- Item 1
- Item 2
- Item 3

1. First
2. Second
3. Third
`
    render(<Markdown content={content} />)
    
    expect(screen.getByText('Item 1')).toBeInTheDocument()
    expect(screen.getByText('First')).toBeInTheDocument()
  })
})

describe('InlineMarkdown', () => {
  it('renders inline markdown without block elements', () => {
    const content = 'This is **bold** and *italic* with `code`'
    render(<InlineMarkdown content={content} />)
    
    expect(screen.getByText('bold')).toBeInTheDocument()
    expect(screen.getByText('italic')).toBeInTheDocument()
    expect(screen.getByText('code')).toBeInTheDocument()
  })
})