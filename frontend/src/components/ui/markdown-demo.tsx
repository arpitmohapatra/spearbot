import React from 'react'
import { Markdown } from './markdown'
import { Card, CardContent, CardHeader, CardTitle } from './card'

const demoContent = `# Markdown Demo

This is a demonstration of **formatted chat responses** with *various* markdown features.

## Code Examples

Here's some JavaScript code:

\`\`\`javascript
function greetUser(name) {
  console.log(\`Hello, \${name}!\`);
  return \`Welcome to the chat, \${name}\`;
}

const user = "Alice";
greetUser(user);
\`\`\`

And some Python:

\`\`\`python
def calculate_fibonacci(n):
    if n <= 1:
        return n
    return calculate_fibonacci(n-1) + calculate_fibonacci(n-2)

# Generate first 10 Fibonacci numbers
for i in range(10):
    print(f"F({i}) = {calculate_fibonacci(i)}")
\`\`\`

## Lists and Tables

### Features:
- **Syntax highlighting** for code blocks
- **Copy button** for easy code copying
- **Tables** with proper styling
- **Links** that open in new tabs
- **Blockquotes** for emphasis

### Comparison Table:

| Feature | Before | After |
|---------|--------|-------|
| Code blocks | Plain text | Syntax highlighted |
| Tables | Not supported | Fully styled |
| Links | Plain text | Clickable links |
| Lists | Basic formatting | Enhanced styling |

## Blockquotes

> This is a blockquote that demonstrates how quoted text appears in the chat interface. It's styled with a left border and italic text.

## Inline Elements

You can use \`inline code\`, **bold text**, *italic text*, and [links](https://example.com) within paragraphs.

---

This markdown renderer makes chat responses much more readable and professional!`

export function MarkdownDemo() {
  return (
    <Card className="max-w-4xl mx-auto">
      <CardHeader>
        <CardTitle>Markdown Chat Response Demo</CardTitle>
      </CardHeader>
      <CardContent>
        <Markdown content={demoContent} />
      </CardContent>
    </Card>
  )
}