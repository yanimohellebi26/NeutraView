import React, { useState } from 'react';
import { Container, Box, TextField, Button, Typography, Tabs, Tab, Paper } from '@mui/material';
import SearchResults from '../components/SearchResults';
import StorySummary from '../components/StorySummary';
import Suggestions from '../components/Suggestions';
import axios from 'axios';

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;
  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`simple-tabpanel-${index}`}
      aria-labelledby={`simple-tab-${index}`}
      {...other}
    >
      {value === index && (
        <Box sx={{ p: 3 }}>
          {children}
        </Box>
      )}
    </div>
  );
}

const Home: React.FC = () => {
  const [searchQuery, setSearchQuery] = useState('');
  const [activeTab, setActiveTab] = useState(0);
  const [searchResults, setSearchResults] = useState<any>(null);
  const [storySummary, setStorySummary] = useState<any>(null);
  const [suggestions, setSuggestions] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const handleSearch = async () => {
    setLoading(true);
    try {
      const response = await axios.get(`http://localhost:8000/search/${searchQuery}`);
      setSearchResults(response.data);
    } catch (error) {
      console.error('Erreur lors de la recherche:', error);
    }
    setLoading(false);
  };

  const handleGetSummary = async () => {
    setLoading(true);
    try {
      const response = await axios.get(`http://localhost:8000/story/${searchQuery}`);
      setStorySummary(response.data);
    } catch (error) {
      console.error('Erreur lors de la récupération du résumé:', error);
    }
    setLoading(false);
  };

  const handleGetSuggestions = async () => {
    setLoading(true);
    try {
      const response = await axios.post('http://localhost:8000/suggestions', {
        prompt: searchQuery,
        favorite_genres: ['Action', 'Science-fiction'],
        available_platforms: ['Netflix', 'Amazon Prime'],
        recent_watched: ['Inception', 'The Matrix']
      });
      setSuggestions(response.data);
    } catch (error) {
      console.error('Erreur lors de la récupération des suggestions:', error);
    }
    setLoading(false);
  };

  return (
    <Container maxWidth="lg">
      <Box sx={{ my: 4 }}>
        <Typography variant="h4" component="h1" gutterBottom>
          NeutraView
        </Typography>
        
        <Paper sx={{ p: 2, mb: 2 }}>
          <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
            <TextField
              fullWidth
              label="Rechercher un film ou une série"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
            <Button
              variant="contained"
              onClick={handleSearch}
              disabled={loading}
            >
              Rechercher
            </Button>
          </Box>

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

        <TabPanel value={activeTab} index={0}>
          {searchResults && <SearchResults results={searchResults} />}
        </TabPanel>

        <TabPanel value={activeTab} index={1}>
          {storySummary ? (
            <StorySummary summary={storySummary} />
          ) : (
            <Button
              variant="contained"
              onClick={handleGetSummary}
              disabled={loading}
            >
              Générer le résumé
            </Button>
          )}
        </TabPanel>

        <TabPanel value={activeTab} index={2}>
          {suggestions ? (
            <Suggestions suggestions={suggestions} />
          ) : (
            <Button
              variant="contained"
              onClick={handleGetSuggestions}
              disabled={loading}
            >
              Obtenir des suggestions
            </Button>
          )}
        </TabPanel>
      </Box>
    </Container>
  );
};

export default Home; 