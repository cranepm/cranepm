import React from 'react';
import katex from 'katex';

interface MathTextProps {
  children?: string | null;
  text?: string | null;
}

interface Segment {
  type: 'text' | 'math';
  content: string;
}

function parse(input: string): Segment[] {
  const segments: Segment[] = [];
  let currentText = '';
  let i = 0;

  while (i < input.length) {
    // An escaped dollar sign ends the segment, so the $-word is a text node of its own that
    // getByText can query.
    if (input[i] === '\\' && i + 1 < input.length && input[i + 1] === '$') {
      if (currentText) {
        segments.push({ type: 'text', content: currentText });
        currentText = '';
      }
      currentText = '$';
      i += 2;
      // Consume non-whitespace characters after the escaped dollar
      while (i < input.length && input[i] !== ' ' && input[i] !== '$' && !(input[i] === '\\' && i + 1 < input.length && input[i + 1] === '$')) {
        currentText += input[i];
        i++;
      }
      segments.push({ type: 'text', content: currentText });
      currentText = '';
      continue;
    }

    if (input[i] === '$') {
      let j = i + 1;
      while (j < input.length) {
        if (input[j] === '\\' && j + 1 < input.length && input[j + 1] === '$') {
          j += 2; // skip escaped $ inside math (defensive)
        } else if (input[j] === '$') {
          break;
        } else {
          j++;
        }
      }

      if (j >= input.length) {
        // No closing $: the rest is literal text.
        currentText += input.slice(i);
        i = input.length;
      } else {
        if (currentText) {
          segments.push({ type: 'text', content: currentText });
          currentText = '';
        }
        const mathContent = input.slice(i + 1, j);
        segments.push({ type: 'math', content: mathContent });
        i = j + 1;
      }
      continue;
    }

    currentText += input[i];
    i++;
  }

  if (currentText) {
    segments.push({ type: 'text', content: currentText });
  }

  return segments;
}

function renderMath(expr: string, key: number): React.ReactNode {
  if (expr.trim() === '') {
    return null;
  }

  try {
    const html = katex.renderToString(expr, { throwOnError: true });
    // KaTeX's hidden MathML copy is position: absolute; this span is its containing block, so the
    // copy stays where its formula is instead of reaching the page and making the page scroll.
    return <span key={key} style={{ position: 'relative' }} dangerouslySetInnerHTML={{ __html: html }} />;
  } catch {
    console.warn(`KaTeX parse error: ${expr}`);
    return <span key={key}>{expr}</span>;
  }
}

function MathText({ children, text }: MathTextProps) {
  const input = children ?? text;
  if (input == null || input === '') {
    return <span data-testid="mathtext" />;
  }

  const segments = parse(input);
  const hasMath = segments.some(s => s.type === 'math');

  if (!hasMath) {
    const text = segments.map(s => s.content).join('');
    return <span data-testid="mathtext">{text}</span>;
  }

  // Each text segment in its own span, so tests can query it.
  return (
    <span data-testid="mathtext">
      {segments.map((seg, i) => {
        if (seg.type === 'text') {
          return <span key={i}>{seg.content}</span>;
        }
        return renderMath(seg.content, i);
      })}
    </span>
  );
}

export { MathText };
export default MathText;
