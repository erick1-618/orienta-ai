import React from 'react'
import './RecomendacaoCard.css'
import { sanitizeText } from '../../utils/textUtils'

export default function RecomendacaoCard({ nome, justificativa, onClick }) {
    return (
        <div className="recomendacao-card" onClick={onClick}>
            <div className="recomendacao-header">
                <h3 className="recomendacao-nome">{sanitizeText(nome)}</h3>
            </div>
            <p className="recomendacao-justificativa">{sanitizeText(justificativa)}</p>
        </div>
    )
}