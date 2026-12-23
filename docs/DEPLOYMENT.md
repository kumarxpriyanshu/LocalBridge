# Public setup website

Publish only the static site directory. The root index.html depends on the local Python API and must stay with the helper. Never expose the local Uvicorn service to the internet.

1. In Cloudflare Workers & Pages create a Pages project with Git integration.
2. Connect the LocalBridge GitHub repository and choose main as production branch.
3. Leave the root directory at the repository root. Choose no framework, set the build command to `exit 0` and the output directory to `site`.
4. Review the preview. Verify that the setup guide opens for an authorized tester and that the deployed output contains only site/index.html.
5. Deploy to the assigned pages.dev address. Push future setup changes to main for automatic updates.

This site is an installation guide. It requires internet to visit. A private repository limits access to its linked setup instructions. Before public launch, replace the pilot link with public installation instructions and reviewed downloads.

[Cloudflare static HTML guide](https://developers.cloudflare.com/pages/framework-guides/deploy-anything/)
