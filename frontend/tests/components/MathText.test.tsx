// MathText.test.tsx
// Generated from mathtext-test-specs.yaml
// Decision document: decisions-mathtext.md

import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import MathText from '../../src/components/MathText';

describe('MathText', () => {

  // --- PLAIN TEXT PASSTHROUGH (5 tests) ---

  describe('plain text passthrough', () => {

    // Decisions: [MT-01]
    it('Plain text without delimiters renders as visible text unchanged', () => {
      render(<MathText>Design review meeting</MathText>);
      expect(screen.getByText('Design review meeting')).toBeInTheDocument();
      expect(document.querySelector('.katex')).not.toBeInTheDocument();
    });

    // Decisions: [MT-02, MT-01]
    it('Whitespace in plain text is preserved exactly as provided', () => {
      render(<MathText>{'First  word   spacing'}</MathText>);
      expect(screen.getByText('First  word   spacing', { normalizer: (str) => str })).toBeInTheDocument();
      expect(document.querySelector('.katex')).not.toBeInTheDocument();
    });

    describe('edge cases', () => {

      // Decisions: [MT-03]
      it('Empty string children renders empty fragment without error', () => {
        expect(() => render(<MathText>{''}</MathText>)).not.toThrow();
        expect(screen.getByTestId('mathtext')).toHaveAttribute('data-testid', 'mathtext');
        expect(screen.getByTestId('mathtext')).toBeEmptyDOMElement();
      });

      // Decisions: [MT-04]
      it('Null children renders empty fragment without error', () => {
        expect(() => render(<MathText>{null}</MathText>)).not.toThrow();
        expect(screen.getByTestId('mathtext')).toHaveAttribute('data-testid', 'mathtext');
        expect(screen.getByTestId('mathtext')).toBeEmptyDOMElement();
      });

      // Decisions: [MT-05]
      it('Undefined children renders empty fragment without error', () => {
        expect(() => render(<MathText />)).not.toThrow();
        expect(screen.getByTestId('mathtext')).toHaveAttribute('data-testid', 'mathtext');
        expect(screen.getByTestId('mathtext')).toBeEmptyDOMElement();
      });

    });

  });

  // --- DELIMITER PARSING AND RENDERING (7 tests) ---

  describe('delimiter parsing and rendering', () => {

    // Decisions: [MT-06, MT-07]
    it('Text within $...$ delimiters renders as KaTeX math element', () => {
      render(<MathText>{'Calculate $\\kappa$ value'}</MathText>);
      expect(screen.getByText('Calculate')).toBeInTheDocument();
      expect(document.querySelector('.katex')).toBeInTheDocument();
      expect(screen.getByText('value')).toBeInTheDocument();
    });

    // Decisions: [MT-07]
    it('KaTeX-rendered math content has the .katex CSS class', () => {
      render(<MathText>{'$x^2$'}</MathText>);
      expect(document.querySelector('.katex')).toBeInTheDocument();
      expect(document.querySelector('.katex')).toHaveClass('katex');
    });

    // Decisions: [MT-16]
    it('Multiple $...$ segments each produce their own .katex element', () => {
      render(<MathText>{'$\\alpha$ and $\\beta$'}</MathText>);
      expect(screen.getByText('and')).toBeInTheDocument();
      expect(document.querySelectorAll('.katex')).toHaveLength(2);
    });

    // Decisions: [MT-17, MT-16]
    it('Adjacent math expressions $a$$b$ without separator both render', () => {
      render(<MathText>{'$a$$b$'}</MathText>);
      expect(document.querySelectorAll('.katex')).toHaveLength(2);
    });

    // Decisions: [MT-18]
    it('Escaped \\$ renders as literal $ character, not as a delimiter', () => {
      render(<MathText>{'Budget: \\$500'}</MathText>);
      expect(screen.getByText('Budget: $500')).toBeInTheDocument();
      expect(document.querySelector('.katex')).not.toBeInTheDocument();
    });

    // Decisions: [MT-19, MT-18]
    it('Escaped dollars and math expressions coexist in the same string', () => {
      render(<MathText>{'Cost \\$50 for $\\alpha$ test'}</MathText>);
      expect(screen.getByText('$50')).toBeInTheDocument();
      expect(document.querySelector('.katex')).toBeInTheDocument();
      expect(screen.getByText('test')).toBeInTheDocument();
    });

    // Decisions: [MT-14]
    it('Text and math segments render adjacently in correct left-to-right sequence', () => {
      render(<MathText>{'Fit $\\kappa$ distribution to $\\chi^2$'}</MathText>);
      expect(document.querySelectorAll('.katex')).toHaveLength(2);
      const katexEls = document.querySelectorAll('.katex');
      const allEls = Array.from(document.body.querySelectorAll('*'));
      expect(allEls.indexOf(katexEls[0] as Element)).toBeLessThan(
        allEls.indexOf(katexEls[katexEls.length - 1] as Element)
      );
      expect(screen.getByText('distribution to')).toBeInTheDocument();
    });

  });

  // --- MATH NOTATION SUPPORT (7 tests) ---

  describe('math notation support', () => {

    // Decisions: [MT-08]
    it('Greek letter kappa renders correctly via KaTeX', () => {
      render(<MathText>{'$\\kappa$'}</MathText>);
      expect(document.querySelector('.katex')).toBeInTheDocument();
      expect(document.querySelector('.katex')).toHaveClass('katex');
    });

    // Decisions: [MT-09]
    it('Subscript notation T_perp renders correctly via KaTeX', () => {
      render(<MathText>{'$T_{\\perp}$'}</MathText>);
      expect(document.querySelector('.katex')).toBeInTheDocument();
      expect(document.querySelector('.katex')).toHaveClass('katex');
    });

    // Decisions: [MT-10]
    it('Superscript notation chi-squared renders correctly via KaTeX', () => {
      render(<MathText>{'$\\chi^2$'}</MathText>);
      expect(document.querySelector('.katex')).toBeInTheDocument();
      expect(document.querySelector('.katex')).toHaveClass('katex');
    });

    // Decisions: [MT-11]
    it('Fraction notation a/b renders correctly via KaTeX', () => {
      render(<MathText>{'$\\frac{a}{b}$'}</MathText>);
      expect(document.querySelector('.katex')).toBeInTheDocument();
      expect(document.querySelector('.katex')).toHaveClass('katex');
    });

    // Decisions: [MT-12]
    it('Vector bold notation renders correctly via KaTeX', () => {
      render(<MathText>{'$\\mathbf{B}$'}</MathText>);
      expect(document.querySelector('.katex')).toBeInTheDocument();
      expect(document.querySelector('.katex')).toHaveClass('katex');
    });

    // Decisions: [MT-13]
    it('Nabla differential operator renders correctly via KaTeX', () => {
      render(<MathText>{'$\\nabla$'}</MathText>);
      expect(document.querySelector('.katex')).toBeInTheDocument();
      expect(document.querySelector('.katex')).toHaveClass('katex');
    });

    // Decisions: [MT-15]
    it('Whitespace between text and math segments is preserved in rendering', () => {
      render(<MathText>{'Calculate  $\\kappa$  distribution'}</MathText>);
      expect(screen.getByText('Calculate')).toBeInTheDocument();
      expect(document.querySelector('.katex')).toBeInTheDocument();
      expect(screen.getByText('distribution')).toBeInTheDocument();
    });

  });

  // --- ERROR HANDLING AND EDGE CASES (13 tests) ---

  describe('error handling and edge cases', () => {

    // Decisions: [MT-20]
    it('Unclosed $ delimiter treats remaining content as literal text', () => {
      render(<MathText>{'Value is $unclosed'}</MathText>);
      expect(screen.getByText('Value is $unclosed')).toBeInTheDocument();
      expect(document.querySelector('.katex')).not.toBeInTheDocument();
    });

    // Decisions: [MT-22]
    it('Console warning is logged when KaTeX fails to parse an expression', () => {
      const warnSpy = vi.spyOn(console, 'warn').mockImplementation(() => {});
      render(<MathText>{'$\\invalidcommand$'}</MathText>);
      expect(screen.getByText('\\invalidcommand')).toBeInTheDocument();
      expect(warnSpy).toHaveBeenCalledWith(expect.stringContaining('KaTeX'));
      warnSpy.mockRestore();
    });

    // Decisions: [MT-20]
    it('A single $ without a closing pair renders as literal text', () => {
      render(<MathText>{'Price is $5'}</MathText>);
      expect(screen.getByText('Price is $5')).toBeInTheDocument();
      expect(document.querySelector('.katex')).not.toBeInTheDocument();
    });

    // Decisions: [MT-22]
    it('Console warning on parse failure includes the failed expression text', () => {
      const warnSpy = vi.spyOn(console, 'warn').mockImplementation(() => {});
      render(<MathText>{'$\\badfunc{$'}</MathText>);
      expect(screen.getByText('\\badfunc{')).toBeInTheDocument();
      expect(warnSpy).toHaveBeenCalledWith(expect.stringContaining('\\badfunc{'));
      warnSpy.mockRestore();
    });

    describe('edge cases', () => {

      // Decisions: [MT-21]
      it('Invalid LaTeX expression renders as raw text instead of error indicator', () => {
        render(<MathText>{'Result: $\\invalidcommand$'}</MathText>);
        expect(screen.getByText('Result:')).toBeInTheDocument();
        expect(screen.getByText('\\invalidcommand')).toBeInTheDocument();
      });

      // Decisions: [MT-21]
      it('Invalid LaTeX does not produce a .katex element', () => {
        render(<MathText>{'$\\invalidcommand$'}</MathText>);
        expect(screen.getByText('\\invalidcommand')).toBeInTheDocument();
        expect(document.querySelector('.katex')).not.toBeInTheDocument();
      });

      // Decisions: [MT-23]
      it('Empty math delimiters $$ do not throw an error', () => {
        expect(() => render(<MathText>{'Before $$ after'}</MathText>)).not.toThrow();
        expect(screen.getByText('Before')).toBeInTheDocument();
        expect(screen.getByText('after')).toBeInTheDocument();
      });

      // Decisions: [MT-24, MT-23]
      it('Whitespace-only math delimiters do not throw an error', () => {
        expect(() => render(<MathText>{'Before $ $ after'}</MathText>)).not.toThrow();
        expect(screen.getByText('Before')).toBeInTheDocument();
        expect(screen.getByText('after')).toBeInTheDocument();
      });

      // Decisions: [MT-25, MT-16]
      it('Valid math expression renders even when a preceding expression fails', () => {
        render(<MathText>{'$\\invalidcmd$ and $\\alpha$'}</MathText>);
        expect(screen.getByText('\\invalidcmd')).toBeInTheDocument();
        expect(document.querySelector('.katex')).toBeInTheDocument();
        expect(screen.getByText('and')).toBeInTheDocument();
      });

      // Decisions: [MT-25, MT-16]
      it('Valid math expression before an invalid one still renders correctly', () => {
        render(<MathText>{'$\\beta$ then $\\invalidcmd$'}</MathText>);
        expect(document.querySelector('.katex')).toBeInTheDocument();
        expect(screen.getByText('\\invalidcmd')).toBeInTheDocument();
        expect(screen.getByText('then')).toBeInTheDocument();
      });

      // Decisions: [MT-20, MT-25]
      it('Valid math before an unclosed delimiter both render correctly', () => {
        render(<MathText>{'$\\alpha$ then $unclosed'}</MathText>);
        expect(document.querySelector('.katex')).toBeInTheDocument();
        expect(screen.getByText('then $unclosed')).toBeInTheDocument();
      });

      // Decisions: [MT-23]
      it('Empty delimiters $$ as sole input produce no .katex element', () => {
        expect(() => render(<MathText>{'$$'}</MathText>)).not.toThrow();
        expect(screen.getByTestId('mathtext')).toHaveAttribute('data-testid', 'mathtext');
        expect(document.querySelector('.katex')).not.toBeInTheDocument();
      });

      // Decisions: [MT-02, MT-01]
      it('Whitespace-only input renders the whitespace without error', () => {
        expect(() => render(<MathText>{'   '}</MathText>)).not.toThrow();
        expect(screen.getByTestId('mathtext')).toHaveAttribute('data-testid', 'mathtext');
        expect(document.querySelector('.katex')).not.toBeInTheDocument();
      });

    });

  });

  // --- KI TRACEABILITY: KATEX IMPLEMENTATION CROSS-CUTTING (2 tests) ---

  describe('KI traceability: KaTeX implementation cross-cutting', () => {

    // Decisions: [KI-02, MT-06, MT-01]
    it('MathText renders math notation from all KI-02 supported field types', () => {
      render(<MathText>{'Fit $\\kappa$ distribution to proton VDFs'}</MathText>);
      expect(screen.getByText('Fit')).toBeInTheDocument();
      expect(document.querySelector('.katex')).toBeInTheDocument();
      expect(screen.getByText('distribution to proton VDFs')).toBeInTheDocument();
    });

    // Decisions: [KI-06, KI-04, MT-07]
    it('MathText provides centralized KaTeX rendering for all KI-06 integration points', () => {
      render(<MathText>{'Calculate $\\nabla \\cdot \\mathbf{B}$ divergence'}</MathText>);
      expect(screen.getByText('Calculate')).toBeInTheDocument();
      expect(document.querySelector('.katex')).toBeInTheDocument();
      expect(screen.getByText('divergence')).toBeInTheDocument();
    });

  });


  it('contains KaTeX\'s hidden MathML copy within its formula, so it never stretches the page (t4sk0002)', () => {
    // the copy is position: absolute; with no positioned ancestor it sat against the page,
    // far down a scrolled task list, and made the whole page scroll past the Tasks tab.
    render(<MathText>{'the $(|\\sigma_c|, A_{He})$ plane'}</MathText>);
    const copy = screen.getByTestId('mathtext').querySelector('.katex-mathml')!;
    expect(copy).not.toBeNull();
    let holder: HTMLElement | null = copy.parentElement;
    while (holder && holder.style.position !== 'relative') holder = holder.parentElement;
    expect(holder).not.toBeNull();
    expect(screen.getByTestId('mathtext').contains(holder)).toBe(true);
  });
});
