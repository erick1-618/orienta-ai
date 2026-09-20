/**
 * Utilitário para higienização e tratamento de caracteres de escape e entidades HTML.
 */

export function sanitizeText(text) {
    if (text === null || text === undefined) return ''
    if (typeof text !== 'string') return String(text)

    return text
        // Decodifica entidades HTML comuns
        .replace(/&quot;/g, '"')
        .replace(/&#39;/g, "'")
        .replace(/&apos;/g, "'")
        .replace(/&amp;/g, '&')
        .replace(/&lt;/g, '<')
        .replace(/&gt;/g, '>')
        .replace(/&nbsp;/g, ' ')
        // Corrige aspas escapadas com barra invertida (\' e \")
        .replace(/\\"/g, '"')
        .replace(/\\'/g, "'")
        // Trata quebras de linha e tabulações literais escapadas
        .replace(/\\r\\n/g, '\n')
        .replace(/\\n/g, '\n')
        .replace(/\\t/g, ' ')
        // Trata barras invertidas duplicadas residuais
        .replace(/\\\\/g, '\\')
        .trim()
}

export function sanitizeArray(arr) {
    if (!Array.isArray(arr)) return []
    return arr.map(item => sanitizeText(item)).filter(Boolean)
}

