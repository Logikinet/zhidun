const express = require('express');
const app = express();
const port = process.env.PORT || 3001;

// Middleware
app.use(express.json());

// Routes
app.get('/', (req, res) => {
  res.json({ message: 'Welcome to Zhishen Dun Backend!' });
});

// Start server
app.listen(port, () => {
  console.log(`Server is running on port ${port}`);
});