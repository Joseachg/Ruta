import { createRoot } from 'react-dom/client'
import { Verificacion } from './Constancia'
import App from './App'
import '@fontsource-variable/dm-sans'
import '@fontsource-variable/source-serif-4'
import '@fontsource-variable/source-serif-4/wght-italic.css'
import './styles.css'
import './acceso.css'
import './expediente.css'

const root = document.getElementById('root')

if (!root) {
  throw new Error('No se encontró el punto de entrada de RUTA.')
}

const token = new URLSearchParams(window.location.search).get('verificar')
createRoot(root).render(token === null ? <App /> : <Verificacion token={token} />)
