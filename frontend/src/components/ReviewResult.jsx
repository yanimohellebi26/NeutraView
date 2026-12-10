import { Card, CardContent, Typography, Box, Chip } from '@mui/material';

const SENTIMENT_COLORS = { positif: 'primary', négatif: 'error' };

const ReviewResult = ({ review }) => {
  const byline = [`Par ${review.author}`, review.date].filter(Boolean).join(' · ');
  const rating =
    review.rating !== null && review.rating !== undefined
      ? `${review.rating} / ${review.rating_scale}`
      : 'sans note';

  return (
    <Card variant="outlined" sx={{ mb: 2 }}>
      <CardContent>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 2, mb: 1 }}>
          <Typography variant="h6" component="h3">
            {review.title}
          </Typography>
          <Chip label={review.source} size="small" variant="outlined" />
        </Box>

        <Typography variant="body2" color="text.secondary" gutterBottom>
          {byline}
        </Typography>

        <Typography variant="body1" sx={{ mb: 1.5 }}>
          {review.content}
        </Typography>

        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Chip
            label={review.sentiment}
            color={SENTIMENT_COLORS[review.sentiment] || 'default'}
            size="small"
          />
          <Typography variant="body2" color="text.secondary">
            Note : {rating}
          </Typography>
        </Box>
      </CardContent>
    </Card>
  );
};

export default ReviewResult;
