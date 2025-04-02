import { useState } from 'react';
import { Container, Box, Tabs, Tab, Paper } from '@mui/material';
import SearchBar from './components/SearchBar';
import ReviewResult from './components/ReviewResult';
import StorySummary from './components/StorySummary';
import SuggestionChat from './components/SuggestionChat';
import { fetchReviewData, fetchStorySummary } from './api/reviewApi';
import { fetchSuggestions } from './api/suggestApi';

function App() {
  const [activeTab, setActiveTab] = useState(0);
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [results, setResults] = useState(null);
  const [storySummary, setStorySummary] = useState(null);
  const [suggestions, setSuggestions] = useState(null);

  const handleSearch = async (query) => {
    setLoading(true);
    setError(null);
    setSearchQuery(query);
    
    try {
      const data = await fetchReviewData(query);
      setResults(data);
    } catch (err) {
      setError('Une erreur est survenue lors de la recherche.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleGetSummary = async () => {
    setLoading(true);
    setError(null);
    
    try {
      const data = await fetchStorySummary(searchQuery);
      setStorySummary(data);
    } catch (err) {
      setError('Une erreur est survenue lors de la récupération du résumé.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleGetSuggestions = async (prompt) => {
    setLoading(true);
    setError(null);
    
    try {
      const data = await fetchSuggestions(prompt, {
        favorite_genres: ['Action', 'Science-fiction'],
        available_platforms: ['Netflix', 'Amazon Prime'],
        recent_watched: ['Inception', 'The Matrix']
      });
      setSuggestions(data);
    } catch (err) {
      setError('Une erreur est survenue lors de la récupération des suggestions.');
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Container maxWidth="lg">
      <Box sx={{ my: 4 }}>
        <h1 className="text-3xl font-bold mb-6">NeutraView</h1>
        
        <SearchBar onSearch={handleSearch} loading={loading} />
        
        {error && (
          <Paper elevation={3} sx={{ p: 2, mb: 2, bgcolor: 'error.light', color: 'error.contrastText' }}>
            {error}
          </Paper>
        )}

        <Paper elevation={3} sx={{ mb: 2 }}>
          <Tabs
            value={activeTab}
            onChange={(_, newValue) => setActiveTab(newValue)}
            aria-label="basic tabs example"
          >
            <Tab label="Avis" />
            <Tab label="Résumé" />
            <Tab label="Suggestions" />
          </Tabs>
        </Paper>

        {activeTab === 0 && results && (
          <Box>
            {results.reviews.map((review, index) => (
              <ReviewResult key={index} review={review} />
            ))}
          </Box>
        )}

        {activeTab === 1 && (
          <Box>
            {storySummary ? (
              <StorySummary summary={storySummary} />
            ) : (
              <Paper elevation={3} sx={{ p: 2, textAlign: 'center' }}>
                <button
                  onClick={handleGetSummary}
                  disabled={loading || !searchQuery}
                  className="px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600 disabled:bg-gray-400"
                >
                  {loading ? 'Génération...' : 'Générer le résumé'}
                </button>
              </Paper>
            )}
          </Box>
        )}

        {activeTab === 2 && (
          <Box sx={{ height: '70vh' }}>
            <SuggestionChat onSendMessage={handleGetSuggestions} />
          </Box>
        )}
      </Box>
    </Container>
  );
}

export default App;
