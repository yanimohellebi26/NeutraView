import React, { useState } from 'react';
import { TextField, Button, Box, Paper } from '@mui/material';
import SearchIcon from '@mui/icons-material/Search';

const SearchBar = ({ onSearch, loading }) => {
  const [query, setQuery] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (query.trim()) {
      onSearch(query);
    }
  };

  return (
    <Paper elevation={3} sx={{ p: 2, mb: 3 }}>
      <Box component="form" onSubmit={handleSubmit} sx={{ display: 'flex', gap: 2 }}>
        <TextField
          fullWidth
          label="Rechercher un film ou une série"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          disabled={loading}
          InputProps={{
            startAdornment: <SearchIcon sx={{ mr: 1, color: 'action.active' }} />,
          }}
        />
        <Button
          type="submit"
          variant="contained"
          disabled={loading || !query.trim()}
          sx={{ minWidth: '120px' }}
        >
          {loading ? 'Recherche...' : 'Rechercher'}
        </Button>
      </Box>
    </Paper>
  );
};

export default SearchBar;
