
/* FULL-PAGE AUTHENTICATION LAYOUT */

.stApp {
    background: #F6F0E7 !important;
}

[data-testid="stHeader"],
[data-testid="stFooter"] {
    display: none !important;
}

[data-testid="stAppViewContainer"] {
    padding: 0 !important;
}

[data-testid="stMain"] {
    padding: 0 !important;
}

[data-testid="stMain"] .block-container {
    max-width: 1500px !important;
    width: 100% !important;
    padding: 0 24px !important;
    margin: 0 auto !important;
}

/* Make both columns stretch equally */
[data-testid="stHorizontalBlock"] {
    align-items: stretch !important;
    gap: 28px !important;
}

/* LEFT MAROON PANEL */
.auth-left-panel {
    height: calc(100vh - 24px) !important;
    min-height: 620px !important;
    box-sizing: border-box !important;
    background: #702D3B;
    color: #FFF8EE;
    border-radius: 5px;
    padding: 48px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}

.auth-left-panel .brand {
    font-size: 20px;
    font-weight: 700;
    color: #FFF8EE;
}

.auth-left-panel .headline {
    color: #FFF8EE;
    font-size: 32px;
    line-height: 1.3;
    font-weight: 700;
    margin-bottom: 25px;
}

.auth-left-panel .features {
    color: #FFF8EE;
    font-size: 15px;
    line-height: 2.7;
}

.auth-left-panel .footer {
    color: #FFF8EE;
    font-size: 12px;
}

/* RIGHT WHITE PANEL */
div[data-testid="stVerticalBlockBorderWrapper"] {
    height: calc(100vh - 24px) !important;
    min-height: 620px !important;
    max-height: calc(100vh - 24px) !important;
    box-sizing: border-box !important;
    background: #FFFEFC !important;
    border: 1px solid #E9DFD2 !important;
    border-radius: 16px !important;
    box-shadow: 0 10px 30px rgba(70,35,45,.07);
    padding: 28px !important;
    overflow-y: auto !important;
}

/* NAVIGATION TABS */
div[data-testid="stRadio"] > label {
    display: none !important;
}

div[data-testid="stRadio"] [role="radiogroup"] {
    display: flex;
    flex-direction: row;
    justify-content: space-between;
    gap: 10px;
}

div[data-testid="stRadio"] [role="radiogroup"] label {
    font-size: 13px !important;
    color: #59434A !important;
    padding: 8px 5px 12px !important;
    border-radius: 0 !important;
    border-bottom: 2px solid transparent;
}

div[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) {
    color: #702D3B !important;
    border-bottom: 2px solid #702D3B !important;
    font-weight: 700 !important;
}

div[data-testid="stRadio"] [role="radiogroup"] label > div:first-child {
    display: none !important;
}

/* FORM BUTTONS */
div[data-testid="stFormSubmitButton"] button {
    background: #702D3B !important;
    color: #FFF8EE !important;
    -webkit-text-fill-color: #FFF8EE !important;
    border: none !important;
    border-radius: 8px !important;
    min-height: 44px;
    font-weight: 600;
}

div[data-testid="stFormSubmitButton"] button p {
    color: #FFF8EE !important;
    -webkit-text-fill-color: #FFF8EE !important;
}

/* ACCOUNT SWITCH LINK */
.auth-switch-text {
    text-align: center;
    color: #59434A;
    font-size: 13px;
    margin-top: 14px;
    margin-bottom: 0;
}

div[data-testid="stButton"] button {
    background: transparent !important;
    color: #702D3B !important;
    -webkit-text-fill-color: #702D3B !important;
    border: none !important;
    text-decoration: underline;
    padding: 2px 0 !important;
    min-height: 28px;
    font-weight: 600;
}

div[data-testid="stButton"] button p {
    color: #702D3B !important;
    -webkit-text-fill-color: #702D3B !important;
}
