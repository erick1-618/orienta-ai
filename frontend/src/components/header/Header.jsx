// Header react
import React, { useState } from "react";
import "./Header.css";
import { useNavigate } from "react-router-dom";
import logo from "../../assets/logo.png"

const Header = () => {
    const navigate = useNavigate();
    const [menuAberto, setMenuAberto] = useState(false);

    const handleNavigate = (path) => {
        setMenuAberto(false);
        navigate(path);
    };

    return (
        <header>
            <div className="header-brand">
                <img
                    src={logo}
                    alt="Logo Orienta AI"
                    id="logo"
                    onClick={() => handleNavigate("/")}
                    style={{ cursor: "pointer" }}
                />
            </div>

            <button
                className={`menu-toggle ${menuAberto ? 'aberto' : ''}`}
                onClick={() => setMenuAberto(!menuAberto)}
                aria-label={menuAberto ? "Fechar menu" : "Abrir menu"}
                aria-expanded={menuAberto}
            >
                <span className="hamburger-line"></span>
                <span className="hamburger-line"></span>
                <span className="hamburger-line"></span>
            </button>

            <nav className={`header-right ${menuAberto ? 'aberto' : ''}`}>
                <p className="underline-anim" onClick={() => handleNavigate("/")}>Início</p>
                <p className="underline-anim" onClick={() => handleNavigate("/professores")}>Base de Professores</p>
                <p className="underline-anim" onClick={() => handleNavigate("/sobre")}>Sobre</p>
                <p className="underline-anim" onClick={() => handleNavigate("/admin-login")}>Login Admin</p>
            </nav>
        </header>
    );
};

export default Header;