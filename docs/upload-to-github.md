# Upload this project to GitHub (beginner guide)

Your repo: https://github.com/pudasainikritan5-cmyk/finance-shorts-studio

Never share your GitHub password, OTP, recovery codes, or access token with anyone, including in chat.

## Option A — GitHub Desktop (easiest for folders)

1. Install GitHub Desktop from https://desktop.github.com and sign in.
2. In GitHub Desktop choose **File → Clone repository**, select `pudasainikritan5-cmyk/finance-shorts-studio`, and pick a folder on your computer.
3. Unzip `finance-shorts-studio-v1.zip`.
4. Copy everything **inside** the unzipped folder into the cloned repo folder. If Windows/Mac asks about replacing `README.md`, `LICENSE`, and `.gitignore`, choose **Replace**.
5. Do not copy `node_modules`, `out`, or `build` if you see them — they are generated files.
6. Return to GitHub Desktop. You should see many changed files.
7. In the bottom-left summary box type: `Add finance Shorts studio v1`
8. Click **Commit to main**, then **Push origin**.
9. Open your repo on github.com and refresh. You should see `src`, `scripts`, `tools`, `notebooks`, and `docs`.

## Option B — Web upload (no install)

1. Unzip `finance-shorts-studio-v1.zip` on your computer.
2. Open your repo on github.com.
3. Click **Add file → Upload files**.
4. Drag the unzipped files and folders into the upload area. Upload in a few batches if the browser struggles: first `src`, then `scripts`, then `tools`, then the rest.
5. Scroll down, write commit message `Add finance Shorts studio v1`, and click **Commit changes**.
6. If `README.md`, `LICENSE`, or `.gitignore` already exist, GitHub may ask you to replace them — that is expected; the new versions are the project versions.

## After upload

1. Open the **Actions** tab. The `test` workflow should run and pass.
2. Open `notebooks/Render_in_Colab.ipynb` on GitHub and click the Colab badge if present, or download the notebook and open it in Google Colab.
3. Render one example with the silent engine first to confirm the pipeline, then switch to Kokoro or Chatterbox for a real voice.

## Safety rules for a public repo

- Anyone can view and fork public code. That is normal for open source.
- Never commit `.env`, API keys, tokens, passwords, or private scripts you do not want public.
- Finished MP4s belong in Google Drive/YouTube, not in Git.
