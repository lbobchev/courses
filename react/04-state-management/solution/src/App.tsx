import { createContext, useContext } from 'react'
import { ProductList } from './components/ProductList'
import { Cart } from './components/Cart'
import { useCartStore } from './store/cartStore'

type Theme = 'light' | 'dark'
const ThemeContext = createContext<Theme>('light')

function Header() {
  const totalItems = useCartStore(s => s.totalItems())
  const theme = useContext(ThemeContext)

  return (
    <header style={{
      background: theme === 'dark' ? '#333' : '#f5f5f5',
      color: theme === 'dark' ? '#fff' : '#000',
      padding: '1rem',
      display: 'flex',
      justifyContent: 'space-between',
      alignItems: 'center',
    }}>
      <h1>Shop</h1>
      <span>Cart items: {totalItems}</span>
    </header>
  )
}

function App() {
  return (
    <ThemeContext value="dark">
      <div style={{ minHeight: '100vh' }}>
        <Header />
        <div style={{ display: 'flex', gap: '2rem', padding: '1rem' }}>
          <div style={{ flex: 2 }}>
            <ProductList />
          </div>
          <div style={{ flex: 1 }}>
            <Cart />
          </div>
        </div>
      </div>
    </ThemeContext>
  )
}

export default App
