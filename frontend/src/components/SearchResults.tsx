import React from 'react';
import { Card, CardContent, Typography, Box, Grid, Chip, Rating } from '@mui/material';
interface Review {
  title: string;
  content: string;
  author: string;
  date: string;
  source: string;
  sentiment: string;
  confidence: number;
  url: string;
}

interface SearchResultsProps {
  results: {
    reviews: Review[];
    summary: string;
    user_profiles: any[];
  };
}

const SearchResults: React.FC<SearchResultsProps> = ({ results }) => {
  return (
    <Box>
      {results.summary && (
        <Card sx={{ mb: 4 }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              Résumé des avis
            </Typography>
            <Typography variant="body1">
              {results.summary}
            </Typography>
          </CardContent>
        </Card>
      )}

      <Grid container spacing={3}>
        {results.reviews.map((review, index) => (
          <Grid item xs={12} key={index}>
            <Card>
              <CardContent>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', mb: 2 }}>
                  <Typography variant="h6">
                    {review.title}
                  </Typography>
                  <Chip
                    label={review.source}
                    color="primary"
                    size="small"
                  />
                </Box>

                <Typography variant="body2" color="text.secondary" gutterBottom>
                  Par {review.author} le {review.date}
                </Typography>

                <Typography variant="body1" paragraph>
                  {review.content}
                </Typography>

                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                  <Chip
                    label={review.sentiment}
                    color={review.sentiment === 'positif' ? 'success' : 
                           review.sentiment === 'négatif' ? 'error' : 'default'}
                    size="small"
                  />
                  <Rating
                    value={review.confidence / 20}
                    precision={0.5}
                    readOnly
                    size="small"
                  />
                  <Typography variant="body2" color="text.secondary">
                    {Math.round(review.confidence)}% de confiance
                  </Typography>
                </Box>
              </CardContent>
            </Card>
          </Grid>
        ))}
      </Grid>
    </Box>
  );
};

export default SearchResults; 