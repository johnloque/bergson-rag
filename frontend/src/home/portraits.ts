/* Bergson drawn in squares of four greens, after two photographs in the public domain, which are not in
   the repository: Pierre Petit, 1878, and Henri Manuel, undated (Library of Congress, ggbain.38388). */

/** Tones 1 to 4, from the darkest; 0 leaves the ground. */
export const TONES = ['', '#103d38', '#0b5c53', '#6eafa2', '#f8fbfa']
export const COLUMNS = 120
export const ROWS = 85
export const LOGO_SIDE = 32
/** What the logo shows of the mature portrait, as shares of its width and height. */
export const LOGO_CROP = { x: 0.312, y: 0.016, width: 0.4726, height: 0.6684 }

/** Row after row, a letter for a tone (a is 0) and how many squares it lasts. */
function read(runs: string): Uint8Array {
  const tones: number[] = []
  for (const [, letter, count] of runs.matchAll(/([a-e])(\d*)/g))
    tones.push(...Array<number>(Number(count || 1)).fill(letter.charCodeAt(0) - 97))
  return Uint8Array.from(tones)
}

export const YOUNG = read(
  'a304dc3d3c4a106d8cdc3d2ca101d3c2d5c4b2d3c2a98d2c7dc2d4cd6ca94d2c2d8c3d3c2b2d4c2a91c3d5cd6c4b4cd5ca88c3bc2dc2dc' +
  '2d6c6b2cdcdc2ba86cdcb3cd3c2d7c5b3c3d2cb2a84cd6c2d2c6d3cb6d2c3d2cb2a82cdc4d2c9b10c2d3c2dcbca81bcdc3d2c2dcb2c5b4' +
  'cb3c3bcdcd2cbc2a79bcdc6d4c2de3d2b3c3d3b2cd2c2b4a79cd5cd7e8d2c4b5cd4cb2a78d3c2d9e12d2cb6cdc3b2a77cd2cb4c3d4e13d' +
  '6c3b6a77dc3d2cd2c4de21d2b5a78db2c4d2cbc2e23dcb4a78dc3b3cdcb2ce24d3cba78c4b2c2b4de28ba79c3b8de28ca79d2cb8d2e27b' +
  'a80cb9ce24d2e2a82bd3b5de24d2eda82e5db3e28ca82e5db2ce28ca82e6cbde8d4c2de13ba82e7be8dcb7ce5d3e2da83e2c3e11cb9c3b' +
  '5cd2a83e18d3cb3d3b8ca83e19d2cbd2e3b7c2a84e18d4e5cb3cb2dca84e18d3e6c5bcda86e26d2c4d2a88e24d3cd2eda89dbe21d4e3da' +
  '89ed2e20d3e2deba89e15d2e6d2e2d3a90e14d2e7d3e3ca89ce24d3edba86b4e18cdedc2d4ca85b3cb2e15d3b5e2d3ca82b4cdcb2e13dc' +
  '2b7ce2d2ba80b2cd5cbce13b11cedca78bc2d3c5b2de16dcb6cedba75cb2c4dc6b2de18dcb3cd2ca73c15dcb2de6d2e8dc4d4cba71c17d' +
  'cb2ce6d3e5d2c5d3cb3ca66c20db2c2dede2d4e8dc2d4b4c2a62c24b2cbdede2d3c2de11dcb5cba56b4cd2c11bc10b2cbce2d2e3dcbde9' +
  'd2b7cba54b4cdc12b2c10b2cbce2d2e5cbd2ed2ed5b7cb3a50b6cdc12bc11b2c2be2d2e6cb2c5b3eb12a48b7c13b2dc10b2c2bded2e6cb' +
  '8d2eb8cb4ca45b8c3b4c3bc2bcdc10b3cbcd5e2d2c2b6ce3b8cb5c2a43b8c3b5cb2cb2dc11b3cb2cd9c2b4ce3cb14c4a40b9c3b5cbc2b2' +
  'd2c10b3c2b3cd6c6be2db18c3a38b10c3b5cbc2b3d3c7db3c2b5cd3c5b2e2b22c3a35b10c2b7c3b5c2d2c5db3c2b2c2b2c2dcb5d2b23c5' +
  'a33b10c2b7c3b8c5dcb3c3b2cb37c6a30b12cb7c2b5cb4c2bcdcb3c3b2c2b36c2bc4a29b12c2b6c2b5c2b2c2b2cdcb4c2b2c2b41c2ba27' +
  'b13c2b6cb6c5b3cdcb5cb3cb41c2b2a26b21cb5c5b3cd2b52cb3a26b21cb5c4b4cd2b57a24b14c2b12cdcb5d2cb27cb8c3b19a23b14c2b' +
  '12d2b5cd2cb10d2c3b12cb29ca23b14c2b11c3b4c2d2cb10de5dcb8cb30cba21b28c4b2c4db11ce6db7c2b30cb2a20b28c2b2cbc4db12e' +
  '6cb7c2b29cb3a20b27cdcb2cb2c3db12ce4db8c2b29cb4a18b28cdcb3c4dcb13e4b8c3b28cb6a17b27c4b3c3d2cb13ce2db8dcb29cb6a1' +
  '7b27c3b4cdc2dcb14e2b9d2b37a16b26c4b5dc2dcb20c3bcd2b37a16b35cd3b19c3b3cd2b37a15b36cd3b16c3b6d2cb38a14b37d2cb25d' +
  '2cb38a14b37d2cb24cd2cb38a14b37d2cb24cd2cb38a14b16cb20cdb25d3cb39a13b16c2b19cdcb24d3cb39a12b18cb6cb13dcb23cd3b4' +
  '0a12b18c2b5cb13dcb23d3cb40a7',
)

export const MATURE = read(
  'a659de5d3c4a104de12d2c2b2a99ce15d3cb3a96e20dcb4a93e21dcb5a90de22d2cb4a89de24d2cb4a88e24d3c2b4a86e22d2ed2edcb4a' +
  '86e22d5edcb5a84e23d7c2b4a84e23d8cb4a84e22d9cb4a84e22d9cb4a84e22d9cb4ca83e22d2ed4cdcb4ca83e2d2c2de18d4c3b4ca83e' +
  '2c2b4cde6d2c2dcd7c3b4a84ded2c4b2de3cb10c2d3c2b4a84ce2dc7dedcbc11d4cb4a84e3c8dec11d6c2b4a84e3d2cbc3de2c10d2cd4c' +
  '3b2ca84e6bc3de2c4b3c3d2c2de2c3b2e2a83e6d3e4c6bdc2d5e2d3ce4a82e13c4de2d2c2d4edc3edc3a82e13c3d2e4d3ede2dc2d2c3ba' +
  '82e12dc2d3e4de3d3c3dc2dcba82e12dc2d4e7d2c4edbdcba82e12dc3de8d2c5e2becba82de11dc3de7d3c5edbdb2a82de11c5de6d4c6d' +
  '2ba84e11c5d2e4d3c6bedb2a84de5de3dc6d3ed3c6d2cb2a86e5de2cb5cd7c7de2ba87e5d3cb5cd3e2d2c7dc2a89e5dc2b6cd2e2d3c5a9' +
  '3e5dc2bcb5c2e2d2ec5a93e5c6b4c2e2d2ec4a95e6dc2b6ce2d3c4a95e9d6e2dcdc5a95e7d6e4dc3b3ca94bde6d6e3dc4b5a92b2de9de5' +
  'dc2b8a89b4e14d2c2b3ce2b4a87b5e13d2cb4de2db6a83b7e10d3c2b3ce4db7a81b8e6d4c3b3cde5cb9a78b9e6dc2b4c2de7b12a75b10d' +
  'e21db15a70b13de20cb17a67b14cde18db21a62b17cde16db24a58b20cde13dcb28a53b23cde10dc2b31a50b25c2e6d2c3b35a45b29ced' +
  '2cb43a41b82a36b86a31b91a27b94a24b97a21b100a19b49edb51a16b51dcb3ceb47a14b57edb48a12b57cecb49a10b58e2b50a9b59edb' +
  '50a8b59deb51a7b60edb51a7b59ceb52a6b60e2b52a6b59cecb52a5b60deb53a4b61edb53a4b60deb54a4b60e2b54a3b61c2b54a3b117a' +
  '3b117',
)

export const LOGO = read(
  'a76e4d2c2a21de9dcb2a17e12db3a15e13d2b2a14e14d2cb2a13e12d4cb3a11e13d5cb2a11e13d5cb2a11e13d5cb2a11e2c2de9d4b3a11' +
  'dedc2bdedb5cd3cbca11ded2c2dec7d3cbca11de2dc2dec6d4cbda11e8c2d3cd2edcd3a10e8cde5dedc3ba10e7dcd2e4dc2dcdba10e7dc' +
  'de4d2c2dcdba11e6c3de2d3c5a12e3dedc3d2edc4dcba13e2d2cb2cd4c4dca14e3dc2b2c2ed2c2a17e3dc2b3ced2c2a18e4d4ed2c3a17c' +
  'e4d3e2c2b3a16bce8dc3eb3a12b3ce6dcb2de2b4a10b4ce4c2b2ce3db6a7b6e12cb8a3b8ce11b21ce8db13',
)
