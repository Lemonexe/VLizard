import { readFileSync } from 'node:fs';

import { expect, test, type Locator, type Page } from '@playwright/test';

import { REMOTE_PACKAGE_JSON_URL } from '../src/adapters/io/URL.ts';
import packageJson from '../package.json' with { type: 'json' };

const dataset = 'Kurihara1993';
const system = 'MeOH-H2O';

function readFixture(path: string) {
    return readFileSync(new URL(`../../appPy/${path}`, import.meta.url), 'utf8')
        .trimEnd()
        .split(/\r?\n/)
        .slice(1);
}

async function pasteIntoSpreadsheet(spreadsheet: Locator, text: string) {
    await spreadsheet.getByRole('cell').first().click();
    await spreadsheet.evaluate((element, value) => {
        const cell = document.activeElement;
        if (!cell || !element.contains(cell)) throw new Error('The spreadsheet did not receive focus.');
        const clipboardData = new DataTransfer();
        clipboardData.setData('text/plain', value);
        cell.dispatchEvent(new ClipboardEvent('paste', { bubbles: true, cancelable: true, clipboardData }));
    }, text);
}

async function addVaporModel(page: Page, compound: string, fixture: string) {
    const row = readFixture(fixture).find((line) => line.startsWith(`${compound}\t`));
    if (!row) throw new Error(`Missing ${compound} in ${fixture}.`);
    const [, min, max, ...params] = row.split('\t');

    await page.getByRole('button', { name: 'Add new', exact: true }).click();
    const dialog = page.getByRole('dialog', { name: 'Add vapor pressure model' });
    await dialog.getByLabel('Compound name').fill(compound);
    await dialog.getByRole('combobox', { name: 'Model type' }).click();
    await page.getByRole('option', { name: 'AntoineExt', exact: true }).click();
    await dialog.getByRole('spinbutton', { name: 'min', exact: true }).fill(min);
    await dialog.getByRole('spinbutton', { name: 'max', exact: true }).fill(max);
    await pasteIntoSpreadsheet(dialog.getByTestId('vapor-model-parameters'), params.join('\t'));

    await dialog.getByRole('button', { name: 'Save', exact: true }).click();
    await expect(dialog).toBeHidden();
    await expect(page.getByTestId(`compound-${compound}`).getByRole('cell', { name: 'AntoineExt' })).toBeVisible();
}

async function expectPlot(dialog: Locator) {
    await expect(dialog.getByTestId('result-plot').first().getByRole('img')).toBeVisible();
}

test('create methanol and water, check Kurihara consistency, and save an NRTL fit', async ({ page }) => {
    const browserErrors: string[] = [];
    page.on('pageerror', (error) => browserErrors.push(error.message));
    page.on('console', (message) => {
        if (message.type() === 'error') browserErrors.push(message.text());
    });
    await page.route(REMOTE_PACKAGE_JSON_URL, (route) =>
        route.fulfill({ json: { version: packageJson.version }, headers: { 'access-control-allow-origin': '*' } }),
    );

    try {
        await page.goto('/');
        await page.getByRole('button', { name: 'Pure Compounds' }).click();
        await expect(page.getByText('Click Add New to get started.')).toBeVisible();

        await test.step('Add MeOH and H2O vapor-pressure models', async () => {
            await addVaporModel(page, 'MeOH', 'data/ps/AntoineExt.tsv');
            await addVaporModel(page, 'H2O', 'seed_data/AntoineExt.tsv');
        });

        const datasetRow = page.getByTestId(`dataset-${system}-${dataset}`);
        await test.step('Add the Kurihara dataset', async () => {
            await page.getByRole('button', { name: 'Binary Systems' }).click();
            await page.getByRole('button', { name: 'Add new', exact: true }).click();
            const dialog = page.getByRole('dialog', { name: /Add a new dataset/ });

            await dialog.getByRole('combobox', { name: 'Compound 1' }).fill('MeOH');
            await page.getByRole('option', { name: 'MeOH', exact: true }).click();
            await dialog.getByRole('combobox', { name: 'Compound 2' }).fill('H2O');
            await page.getByRole('option', { name: 'H2O', exact: true }).click();
            await dialog.getByLabel('Dataset name').fill(dataset);

            const rows = readFixture('data/VLE/MeOH-H2O/Kurihara1993.tsv');
            await pasteIntoSpreadsheet(dialog.getByTestId('vle-data-entry'), rows.join('\n'));
            await dialog.getByRole('button', { name: 'Save', exact: true }).click();
            await expect(dialog).toBeHidden();
            await expect(datasetRow.getByRole('cell', { name: String(rows.length), exact: true })).toBeVisible();
        });

        const analyses = page.getByRole('dialog', { name: `Analysis for ${system} ${dataset}` });
        await test.step('Run Fredenslund', async () => {
            await datasetRow.getByRole('button', { name: 'Perform analysis' }).click();
            await analyses.getByRole('button', { name: 'Fredenslund test' }).click();
            await analyses.getByLabel('Legendre polynomial order').fill('4');
            await analyses.getByRole('button', { name: 'Run', exact: true }).click();
            const result = page.getByRole('dialog', { name: `Fredenslund test for ${system} ${dataset}` });
            await expect(result.getByText(/^Data consistency /)).toBeVisible();
            await expectPlot(result);
            await result.getByRole('button', { name: 'Close dialog' }).click();
            await expect(result).toBeHidden();
        });

        await test.step('Run Gamma offset', async () => {
            await analyses.getByRole('button', { name: 'Gamma offset test' }).click();
            const settings = page.getByRole('dialog', { name: 'Gamma offset test specification' });
            await settings.getByRole('button', { name: 'Run', exact: true }).click();
            const result = page.getByRole('dialog', { name: `Gamma offset test for ${system} ${dataset}` });
            await expect(result.getByText(/^Data consistency /)).toBeVisible();
            await expectPlot(result);
            await result.getByRole('button', { name: 'Close dialog' }).click();
            await analyses.getByRole('button', { name: 'Close dialog' }).click();
        });

        await test.step('Optimize and save NRTL', async () => {
            await page.getByRole('button', { name: 'Fitting', exact: true }).click();
            await page.getByRole('button', { name: 'Perform new model fitting' }).click();
            const settings = page.getByRole('dialog', { name: `Perform new model fitting for ${system}` });
            await settings.getByRole('combobox', { name: 'Datasets' }).click();
            await page.getByRole('option', { name: dataset, exact: true }).click();
            await page.keyboard.press('Escape');
            await settings.getByRole('combobox', { name: 'Model type' }).click();
            await page.getByRole('option', { name: 'NRTL', exact: true }).click();
            await settings.getByRole('combobox', { name: 'Params to keep constant' }).click();
            await page.getByRole('option', { name: 'c_12', exact: true }).click();
            await page.keyboard.press('Escape');
            await settings.getByRole('button', { name: 'Optimize & Save' }).click();

            const result = page.getByRole('dialog', { name: `Non-linear regression of NRTL on ${system}, ${dataset}` });
            await expect(result.getByRole('heading', { name: 'Fitted model parameters' })).toBeVisible();
            await expect(result.getByRole('rowheader', { name: 'optimized', exact: true }).first()).toBeVisible();
            await expectPlot(result);
            await result.getByRole('button', { name: 'Close dialog' }).click();

            await page.reload();
            await page.getByRole('button', { name: 'Fitting', exact: true }).click();
            await expect(page.getByTestId(`fit-${system}-NRTL`)).toBeVisible();
        });
    } finally {
        expect.soft(browserErrors, 'Uncaught exceptions and console errors').toEqual([]);
    }
});
