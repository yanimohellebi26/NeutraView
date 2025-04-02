import React from 'react';
import { Card, CardContent, Typography, Box, Grid, Chip } from '@mui/material';

interface Suggestion {
  title: string;
  year?: string;
  format?: string;
  description?: string;
  platforms?: string;
  strengths?: string;
}

interface SuggestionsProps {
  suggestions: {
    analysis: string;
    recommendations: Suggestion[];
    justification: string;
  };
}

const Suggestions: React.FC<SuggestionsProps> = ({ suggestions }) => {
  return (
    <Box sx={{ maxWidth: 1200, margin: 'auto', mt: 4 }}>
      <Card sx={{ mb: 4 }}>
        <CardContent>
          <Typography variant="h5" gutterBottom>
            Analyse de votre demande
          </Typography>
          <Typography variant="body1">
            {suggestions.analysis}
          </Typography>
        </CardContent>
      </Card>

      <Grid container spacing={3}>
        {suggestions.recommendations.map((suggestion, index) => (
          <Grid item xs={12} md={6} key={index}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom>
                  {suggestion.title}
                  {suggestion.year && ` (${suggestion.year})`}
                </Typography>
                
                {suggestion.format && (
                  <Chip
                    label={suggestion.format}
                    color="primary"
                    size="small"
                    sx={{ mr: 1, mb: 1 }}
                  />
                )}
                
                {suggestion.platforms && (
                  <Chip
                    label={suggestion.platforms}
                    variant="outlined"
                    size="small"
                    sx={{ mb: 1 }}
                  />
                )}

                {suggestion.description && (
                  <Typography variant="body2" paragraph sx={{ mt: 2 }}>
                    {suggestion.description}
                  </Typography>
                )}

                {suggestion.strengths && (
                  <Typography variant="body2" color="text.secondary">
                    Points forts : {suggestion.strengths}
                  </Typography>
                )}
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>

      <Card sx={{ mt: 4 }}>
        <CardContent>
          <Typography variant="h6" gutterBottom>
            Pourquoi ces recommandations ?
          </Typography>
          <Typography variant="body1">
            {suggestions.justification}
          </Typography>
        </CardContent>
      </Card>
    </Box>
  );
};

export default Suggestions; 