import React from 'react';
import { Card, CardContent, Typography, Box, Chip, Rating } from '@mui/material';
import { format } from 'date-fns';
import { fr } from 'date-fns/locale';

const ReviewResult = ({ review }) => {
  const getSentimentColor = (sentiment) => {
    switch (sentiment.toLowerCase()) {
      case 'positif':
        return 'success';
      case 'négatif':
        return 'error';
      default:
        return 'default';
    }
  };

  return (
    <Card sx={{ mb: 2 }}>
      <CardContent>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
          <Typography variant="h6" component="div">
            {review.title}
          </Typography>
          <Chip
            label={review.source}
            color="primary"
            size="small"
          />
        </Box>

        <Typography variant="body2" color="text.secondary" gutterBottom>
          Par {review.author} le {format(new Date(review.date), 'PPP', { locale: fr })}
        </Typography>

        <Typography variant="body1" paragraph>
          {review.content}
        </Typography>

        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Chip
            label={review.sentiment}
            color={getSentimentColor(review.sentiment)}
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
  );
};

export default ReviewResult;
