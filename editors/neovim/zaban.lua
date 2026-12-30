-- ============================================================================
-- Zabān (زبان) for Neovim 0.8+ — syntax filetype + native LSP, no plugins.
--
-- 1) Copy this file to ~/.config/nvim/plugin/zaban.lua
--    (or paste its contents into your init.lua).
-- 2) For the language server, either:
--      pip install -e /path/to/zaban-language      # provides `zaban-lsp`
--    or set the checkout path in cmd_env below.
-- Syntax highlighting files are in editors/vim (installed by editors/install.sh).
-- ============================================================================

vim.filetype.add({
  extension = {
    zb = "zaban",
    zaban = "zaban",
  },
})

vim.api.nvim_create_autocmd("FileType", {
  pattern = "zaban",
  callback = function()
    local root = vim.fs.root(0, { ".git", "pyproject.toml" }) or vim.fn.getcwd()

    local cmd
    if vim.fn.executable("zaban-lsp") == 1 then
      cmd = { "zaban-lsp" }
    else
      -- Runs the server as a module. If Zabān is not pip-installed, set
      -- ZABAN_HOME to the zaban-language checkout and add cmd_env below.
      cmd = { "python3", "-m", "zaban.lsp" }
    end

    vim.lsp.start({
      name = "zaban-lsp",
      cmd = cmd,
      root_dir = root,
      -- Uncomment and adjust when running straight from a checkout:
      -- cmd_env = { PYTHONPATH = "/absolute/path/to/zaban-language" },
    })
  end,
})
