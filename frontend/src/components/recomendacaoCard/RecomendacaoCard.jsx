import React from 'react'
import './RecomendacaoCard.css'

export default function RecomendacaoCard({ nome, justificativa, onClick }) {
    return (
        <div className="recomendacao-card" onClick={onClick}>
            <div className="recomendacao-header">
                <h3 className="recomendacao-nome">{nome}</h3>
            </div>
            <p className="recomendacao-justificativa">{justificativa}</p>
        </div>
    )
}