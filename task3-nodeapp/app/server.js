// Basic Node.js web app — DevOps ETE Task 3.
// Simple "notes" API backed by MongoDB, used to demonstrate
// Git branching + GitHub Actions + Docker + Docker Compose.
const express = require("express");
const { MongoClient } = require("mongodb");

const app = express();
app.use(express.json());

const PORT = process.env.PORT || 3000;
const MONGO_URI = process.env.MONGO_URI || "mongodb://localhost:27017";
const DB_NAME = process.env.DB_NAME || "notesdb";

let db;

async function connectDB() {
  const client = new MongoClient(MONGO_URI);
  await client.connect();
  db = client.db(DB_NAME);
  console.log(`Connected to MongoDB at ${MONGO_URI}, db=${DB_NAME}`);
}

app.get("/", (req, res) => {
  res.json({ message: "Notes API is running", version: "1.1.0" });
});

app.get("/health", (req, res) => {
  res.json({ status: "ok" });
});

app.get("/notes", async (req, res) => {
  try {
    const notes = await db.collection("notes").find().toArray();
    res.json(notes);
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.get("/notes/count", async (req, res) => {
  try {
    const count = await db.collection("notes").countDocuments();
    res.json({ count });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

app.post("/notes", async (req, res) => {
  try {
    const { text } = req.body;
    if (!text) return res.status(400).json({ error: "text is required" });
    const result = await db.collection("notes").insertOne({ text, createdAt: new Date() });
    res.status(201).json({ insertedId: result.insertedId });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

if (require.main === module) {
  connectDB()
    .then(() => {
      app.listen(PORT, () => console.log(`Notes API listening on port ${PORT}`));
    })
    .catch((err) => {
      console.error("Failed to connect to MongoDB:", err.message);
      process.exit(1);
    });
}

module.exports = app;
