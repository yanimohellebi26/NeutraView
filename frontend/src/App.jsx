import { useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  CircularProgress,
  Container,
  Paper,
  Tab,
  Tabs,
  Typography,
} from '@mui/material';
import SearchBar from './components/SearchBar';
import ReviewResult from './components/ReviewResult';
import NeutralSummary from './components/NeutralSummary';
import StorySummary from './components/StorySummary';
import SuggestionChat from './components/SuggestionChat';
import { fetchDemoFilms, fetchReviewData, fetchStatus, fetchStorySummary } from './api/reviewApi';
import { fetchSuggestions } from './api/suggestApi';

function FilmCard({ film }) {
  return (
    <Card variant="outlined" sx={{ mb: 3 }}>
      <CardContent>
        <Typography variant="h4" component="h2">
          {film.title}{' '}
          <Typography component="span" variant="h5" color="text.secondary">
            ({film.year})
          </Typography>
        </Typography>
        <Typography variant="body2" color="text.secondary" gutterBottom>
          Réalisation : {film.director}
        </Typography>
        <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', my: 1 }}>
          {film.genres.map((genre) => (
            <Chip key={genre} label={genre} size="small" />
          ))}
        </Box>
        <Typography variant="body1">{film.synopsis}</Typography>
      </CardContent>
    </Card>
  );
}

function App() {
  const [status, setStatus] = useState(null);
  const [demoFilms, setDemoFilms] = useState([]);
  const [activeTab, setActiveTab] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [results, setResults] = useState(null);
  const [storySummary, setStorySummary] = useState(null);

  useEffect(() => {
    fetchStatus()
      .then((data) => {
        setStatus(data);
        if (data.mode === 'demo') {
          return fetchDemoFilms().then((films) => setDemoFilms(films.films));
        }
        return null;
      })
      .catch(() => setError("Le backend ne répond pas. Est-il lancé sur le port 8000 ?"));
  }, []);

  const handleSearch = async (query) => {
    setLoading(true);
    setError(null);
    setStorySummary(null);
    setActiveTab(0);
    try {
      setResults(await fetchReviewData(query));
    } catch (err) {
      setResults(null);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleGetSummary = async () => {
    setLoading(true);
    setError(null);
    try {
      const title = results.film?.title || results.query;
      setStorySummary(await fetchStorySummary(title));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleGetSuggestions = (prompt) => fetchSuggestions(prompt);

  return (
    <Container maxWidth="md" sx={{ py: 4 }}>
      <Box sx={{ mb: 3 }}>
        <Typography variant="h3" component="h1" sx={{ fontWeight: 700 }}>
          NeutraView
        </Typography>
        <Typography variant="subtitle1" color="text.secondary">
          Ce que disent les avis, sans le bruit : répartition des sentiments, points récurrents et résumé
          neutre.
        </Typography>
        {status && (
          <Box sx={{ display: 'flex', gap: 1, mt: 1 }}>
            <Chip size="small" label={status.mode === 'demo' ? 'Mode démo' : 'Mode live (scraping)'} />
            {status.static ? (
              <Chip size="small" variant="outlined" label="Démo statique : réponses pré-calculées par le backend" />
            ) : (
              <Chip
                size="small"
                variant="outlined"
                label={status.llm ? `LLM : ${status.llm_model}` : 'Sans LLM (pas de clé API)'}
              />
            )}
          </Box>
        )}
      </Box>

      <SearchBar onSearch={handleSearch} loading={loading} />

      {demoFilms.length > 0 && (
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap', mb: 3 }}>
          <Typography variant="body2" color="text.secondary">
            Catalogue de démo :
          </Typography>
          {demoFilms.map((film) => (
            <Chip
              key={film.id}
              label={film.title}
              onClick={() => handleSearch(film.title)}
              disabled={loading}
              clickable
            />
          ))}
        </Box>
      )}

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      <Paper variant="outlined" sx={{ mb: 3 }}>
        <Tabs value={activeTab} onChange={(_, value) => setActiveTab(value)} aria-label="Sections">
          <Tab label="Avis" />
          <Tab label="Histoire" disabled={!results} />
          <Tab label="Suggestions" />
        </Tabs>
      </Paper>

      {loading && activeTab !== 2 && (
        <Box sx={{ display: 'flex', justifyContent: 'center', my: 4 }}>
          <CircularProgress />
        </Box>
      )}

      {activeTab === 0 && results && !loading && (
        <Box>
          {results.film && <FilmCard film={results.film} />}
          {results.notice && (
            <Alert severity="info" sx={{ mb: 3 }}>
              {results.notice}
            </Alert>
          )}
          <NeutralSummary summary={results.neutral_summary} total={results.total} />
          <Typography variant="h5" component="h2" sx={{ mb: 2 }}>
            Les {results.total} avis
          </Typography>
          {results.reviews.map((review, index) => (
            <ReviewResult key={`${review.author}-${index}`} review={review} />
          ))}
        </Box>
      )}

      {activeTab === 0 && !results && !loading && !error && (
        <Typography color="text.secondary" sx={{ textAlign: 'center', my: 4 }}>
          Cherchez un titre pour voir l'analyse de ses avis.
        </Typography>
      )}

      {activeTab === 1 && results && !loading && (
        <Box>
          {storySummary ? (
            <StorySummary summary={storySummary} />
          ) : (
            <Paper variant="outlined" sx={{ p: 3, textAlign: 'center' }}>
              <Button variant="contained" onClick={handleGetSummary} disabled={loading}>
                Présenter l'histoire sans spoiler
              </Button>
            </Paper>
          )}
        </Box>
      )}

      {/* Toujours monté pour conserver l'historique de la conversation entre les onglets */}
      <Box sx={{ height: '70vh', display: activeTab === 2 ? 'block' : 'none' }}>
        <SuggestionChat onSendMessage={handleGetSuggestions} />
      </Box>
    </Container>
  );
}

export default App;
